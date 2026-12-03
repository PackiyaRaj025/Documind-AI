# DocuMind AI – Interview Preparation (CodeMonk AI/ML Internship)

Read in this order: **1 → 2 → 3 → 4**, then practise 5–9 aloud.
Before the interview, run the app once on your laptop with 2 real PDFs, so you can say "I tested it".

---

## 1. Your 2-minute project explanation (memorize this)

> "DocuMind AI is a full-stack chatbot that lets you upload multiple PDFs and ask questions about them.
> The frontend is React with Vite and Tailwind. The backend is FastAPI in Python.
>
> When a PDF is uploaded, I extract text page by page with PyPDF, split it into overlapping chunks of
> 1000 characters using LangChain's RecursiveCharacterTextSplitter, convert every chunk into an embedding
> with a Hugging Face sentence-transformer model, and store it in ChromaDB with metadata: file name and
> page number.
>
> When a user asks a question, a LangGraph workflow runs. First a node rewrites follow-up questions into
> standalone ones. Then a retrieve node does similarity search across all PDFs. A check node keeps only
> chunks that are close enough in meaning. A conditional edge then decides: if relevant context exists,
> Gemini generates an answer using only that context; if not, we return 'not enough information' without
> even calling the LLM, which prevents hallucination.
>
> The answer goes back with source citations — file name and page — and the UI shows them under the
> message. Extra features: document summaries, document removal, example questions and clear chat.
>
> Limitations: no OCR for scanned PDFs, and chat history is only kept in the browser session. Next I would
> add streaming, re-ranking and OCR."

## 2. Simple architecture explanation

```
React UI  →  FastAPI  →  LangGraph workflow  →  ChromaDB (search)  →  Gemini  →  answer + sources  →  React UI
```

Think of a **librarian** (retrieval): you ask a question, the librarian finds the 4 most relevant pages
from all your books. Then a **smart writer** (Gemini) reads only those pages and writes the answer.
If the librarian finds nothing useful, we do not ask the writer at all.

Two separate flows:
- **Indexing flow (upload):** PDF → text per page → chunks → embeddings → ChromaDB.
- **Question flow (chat):** question → (rewrite) → embedding → similarity search → filter → Gemini → answer + sources.

---

## 3. Code walkthrough (what / why / how / example)

### Backend

| File | WHAT | WHY | HOW | Example |
|---|---|---|---|---|
| `config.py` | Reads settings from `.env` | Secrets must not be in code | `python-dotenv` loads `backend/.env`; values exposed as constants | API key stays in `.env`, which `.gitignore` excludes |
| `main.py` | Creates the FastAPI app, CORS, includes routers | Entry point of the server | `app.include_router(...)`, `CORSMiddleware` allows `localhost:5173` | Browser on port 5173 calling port 8000 is blocked without CORS |
| `pdf_service.py` | PDF → list of chunks with metadata | LLMs/embeddings need small pieces; citations need page numbers | PyPDF `extract_text()` per page, then `RecursiveCharacterTextSplitter(1000, 150)`; each chunk is a LangChain `Document` with `filename`, `page`, `doc_id` | A 10-page PDF becomes ~30 chunks, each knows its page |
| `embedding_service.py` | Loads the Hugging Face model once | Turn text into meaning-vectors | `HuggingFaceEmbeddings` + `lru_cache` so the slow load happens once; `normalize_embeddings=True` for cosine | "annual leave" and "yearly holidays" get nearby vectors |
| `vector_service.py` | ChromaDB add / delete / search | Store vectors and find nearest ones | One collection, cosine space; `similarity_search_with_score` returns (chunk, distance); delete by `doc_id` filter | Search "leave days" → top 4 chunks from any PDF |
| `registry.py` | JSON file with uploaded-document list | UI needs a list after refresh | Read/write `documents.json` with a `Lock` | Sidebar shows documents after reload |
| `routes/upload.py` | Upload / list / delete endpoints | Frontend integration | Validates extension, size, `%PDF` header; processes each file independently so one bad file doesn't block others | Upload 3 files, 1 is a fake → 2 succeed, 1 error shown |
| `graph/state.py` | The LangGraph state (a `TypedDict`) | Nodes share data through state | Fields: question, history, search_query, retrieved, relevant_docs, found_context, answer, sources | Like a shared notebook passed between workers |
| `graph/workflow.py` | The StateGraph | The required "genuine LangGraph" | 5 nodes, edges, one **conditional edge** (`route_after_check`) | See diagram in README |
| `services/rag_service.py` | Prompts + Gemini calls + source building | Keep LLM logic in one place | Builds `[SystemMessage(context), history, HumanMessage]`; strict "use only the context, else NOT_FOUND" rule | Model must say NOT_FOUND instead of guessing |
| `routes/chat.py` | `/api/chat`, `/api/documents/{id}/summarize` | HTTP layer | Pydantic validates the request; maps errors: 400 no docs, 503 missing key, 502 Gemini failure | Empty question → 422 |

### Frontend

| File | Job |
|---|---|
| `services/api.js` | One Axios instance + one function per endpoint + `getErrorMessage` |
| `pages/Dashboard.jsx` | Owns all state (documents, messages, loading flags); handlers for upload, delete, summarize, ask |
| `components/Sidebar.jsx`, `UploadBox.jsx`, `DocumentList.jsx` | Upload area (drag & drop), status messages, document cards |
| `components/ChatWindow.jsx`, `MessageBubble.jsx`, `SourceList.jsx`, `ChatInput.jsx` | Messages, typing indicator, source chips, input box |

### The important code, explained

**Chunking** (`pdf_service.py`)
```python
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
```
It tries to split at paragraphs first, then lines, then sentences, then words, so chunks stay readable.
Overlap of 150 characters means a sentence cut at the boundary still appears whole in one chunk.

**Retrieval** (`vector_service.py`)
```python
store.similarity_search_with_score(question, k=4)
```
LangChain embeds the question with the same model, Chroma finds the 4 nearest vectors and returns
`(Document, distance)`. Lower distance = more similar.

**The graph** (`workflow.py`)
```python
graph.add_conditional_edges("check_context", route_after_check,
    {"generate_answer": "generate_answer", "insufficient_info": "insufficient_info"})
```
`route_after_check` looks at `state["found_context"]` and returns the name of the next node.

**Why `def` and not `async def` in routes?** Embedding and LLM calls are blocking. Plain `def` routes run in
FastAPI's thread pool, so one slow request does not freeze the server.

---

## 4. Core concepts (18 questions you listed)

**1. What is Generative AI?**
AI that **creates** new content (text, images, code, audio) instead of only classifying or predicting.
Example: ChatGPT writing an email; a classifier only says "spam / not spam".

**2. What is an LLM?**
A Large Language Model is a neural network (Transformer) trained on huge text to predict the next token.
Because it learned grammar, facts and reasoning patterns, it can answer, summarize and write. Gemini is an LLM.
*Limit:* it only knows its training data and can be confidently wrong.

**3. What is RAG?**
Retrieval-Augmented Generation: **first retrieve** relevant text from your own data, **then generate** an
answer using that text as context. *Thanglish:* LLM-ku namma PDF theriyadhu; so first PDF-la irundhu relevant
part-a edutthu LLM-kitta kuduthu "idhaye vachu answer pannu"-nu solrom.
Why: private/fresh data, fewer hallucinations, citations, no retraining.

**4. What are embeddings?**
A list of numbers (vector) representing the **meaning** of text. Similar meaning → vectors close together.
*Thanglish:* Embedding na text-a numbers-a maathuradhu, aana meaning-um serndhu varum.
Ours: `all-MiniLM-L6-v2` gives 384 numbers per chunk.

**4b. How is "closeness" measured?** Cosine similarity/distance (angle between vectors).
Chroma returns distance = 1 − similarity here: 0 is the same meaning; larger is less related.

**5. What is semantic search?**
Searching by **meaning**, not exact keywords. "How many holidays do I get?" can match "24 days of paid
annual leave" although no words are shared. Keyword search (Ctrl+F) would miss it.

**6. What is chunking?**
Cutting long documents into small overlapping pieces. Why: embedding models have input limits, small chunks
give precise retrieval, and we send only relevant pieces to the LLM (cheaper, more accurate).
Trade-off: too small = lost context; too big = vague matches. We used 1000 / 150.

**7. What is a vector database?**
A database built to store vectors and quickly find the nearest ones (approximate nearest neighbour, e.g. HNSW),
together with text and metadata. A normal SQL database cannot search by meaning.

**8. Why ChromaDB?**
Free, open source, runs locally with a persistent folder, no server or account, simple Python API, first-class
LangChain support. Perfect for a student project/demo. For production at scale one might choose
Pinecone, Qdrant, pgvector or Weaviate.

**9. What is LangChain?**
A framework with ready-made building blocks for LLM apps: document loaders, text splitters, embeddings
wrappers, vector store wrappers, chat model wrappers, prompts and chains. We used its splitter, `Document`,
Chroma/Hugging Face/Gemini integrations and message classes.

**10. What is LangGraph?**
A library (from the LangChain team) to build LLM workflows as a **graph**: nodes (functions), edges, a shared
state, conditional branching and loops. It gives you control, branching and (optionally) persistence/memory.

**11. LangChain vs LangGraph?**
- LangChain = **components/toolbox** (loaders, splitters, models, retrievers).
- LangGraph = **orchestration** of steps with state, branching and loops.
We use both: LangChain pieces *inside* LangGraph nodes. A simple linear chain cannot easily say "if no relevant
context, skip the LLM"; a graph can.

**12. Agents vs workflows?**
- **Workflow:** the developer fixes the path in code (ours: rewrite → retrieve → check → answer/refuse). Predictable, cheap, easy to debug.
- **Agent:** the LLM decides which tools to call and how many steps. Flexible but less predictable and more costly.
DocuMind is a workflow with one conditional branch, not an autonomous agent.

**13. What is hallucination?**
The model produces fluent but false or unsupported information. We reduce it by: answering only from retrieved
context, a strict prompt with a `NOT_FOUND` rule, a relevance threshold that skips the LLM entirely, low
temperature (0.2) and showing sources so users can verify. We cannot guarantee zero hallucination.

**14. Why Gemini?**
Free API tier for students, strong quality/speed (Flash models are fast and cheap), good LangChain support
(`langchain-google-genai`), long context. In the architecture the LLM is swappable: only `get_llm()` changes.

**15. How does the complete project work internally?** See sections 1–3. Short version: upload → chunks →
embeddings → Chroma; question → LangGraph → retrieve → filter → Gemini → answer + citations.

**16. What challenges did we solve?**
- Keeping **citations correct** for multiple PDFs: every chunk stores `filename` + `page` + `doc_id` at indexing time.
- **Preventing answers to unrelated questions:** relevance threshold + conditional edge + `NOT_FOUND` rule.
- **Follow-up questions** ("what about sick leave?") don't search well alone: a rewrite node makes them standalone.
- **Bad input:** fake PDFs (check `%PDF` header), empty/scanned PDFs (clear error), size limit, password-protected PDFs.
- **Duplicate file names:** files are saved under a unique `doc_id`.
- **Blocking server:** heavy work in plain `def` routes (thread pool); embedding model loaded once with `lru_cache`.
- **Frontend/backend contract:** one `api.js`, matching Pydantic models, CORS.

**17. Limitations?**
No OCR; no table/image understanding; chat memory only in browser; no auth (shared documents);
fixed similarity threshold needs tuning; summary uses only first ~12,000 characters; single local Chroma.

**18. How would we improve it?**
OCR (Tesseract), streaming responses, re-ranking (cross-encoder), hybrid BM25 + vector search, MMR,
persistent conversations (LangGraph checkpointer/DB), authentication & per-user collections, map-reduce
summaries, Docker deployment, evaluation with RAGAS, caching.

---

## 5. 20 technical interview questions with answers

1. **Walk me through what happens when I upload a PDF.** Validate type/size/header → save as `<doc_id>.pdf` → PyPDF extracts text per page → splitter makes chunks → each chunk gets `doc_id, filename, page` metadata → embeddings are computed → stored in Chroma → record saved in `documents.json` → frontend refreshes the list.
2. **And when I ask a question?** Frontend sends `{question, history}` → LangGraph: rewrite, retrieve top 4, filter by distance, then Gemini (or refuse) → response with answer and sources.
3. **Why overlap in chunks?** To keep ideas that straddle a boundary intact in at least one chunk.
4. **How do you keep citations correct?** Metadata is stored with each chunk at indexing time and returned with the search result; sources are built from exactly the chunks that were sent to Gemini.
5. **How do multiple PDFs work together?** All chunks live in one collection, so one search covers every PDF; `doc_id` allows deleting one PDF's chunks.
6. **What happens if the answer is not in the documents?** Either no chunk passes the threshold (the graph goes to `insufficient_info`, no LLM call) or Gemini replies `NOT_FOUND`, and we show the polite message with no sources.
7. **Why a threshold and not just top-k?** Top-k always returns *something*, even if unrelated. The threshold lets us say "nothing relevant".
8. **What is the downside of a fixed threshold?** It depends on the embedding model and the data; too strict rejects valid questions, too loose allows unrelated ones. Production systems evaluate and tune it, or use a re-ranker.
9. **Why normalize embeddings?** With unit-length vectors, cosine distance is well behaved and consistent across chunks.
10. **How does Chroma search quickly?** An approximate nearest-neighbour index (HNSW) instead of comparing against every vector.
11. **Why store embeddings locally with Hugging Face instead of an API?** Free, private, no rate limits; Gemini is used only for generation.
12. **What does a LangGraph conditional edge do?** Calls a router function with the state; it returns the next node's name.
13. **Why is state a TypedDict?** Gives clear named fields; each node returns only the keys it updates and LangGraph merges them.
14. **How do you handle API failures?** Backend catches exceptions → 502 with a readable message; missing key → 503; the frontend shows these as red error bubbles; if the rewrite step fails we fall back to the original question.
15. **How do you protect secrets?** `.env` loaded by python-dotenv, `.env` in `.gitignore`, only `.env.example` committed.
16. **What is CORS and why needed?** Browsers block cross-origin requests unless the server allows them; React runs on 5173, the API on 8000.
17. **Why Pydantic?** Automatic validation and clear 422 errors (e.g. blank or >2000-character question), plus typed responses and auto-generated docs.
18. **How does follow-up chat work?** The frontend sends the last 6 messages; the rewrite node uses them to make a standalone query; the answer prompt also includes them.
19. **How would you scale this?** Move uploads to object storage, background indexing queue (Celery), hosted vector DB, auth + per-user collections, caching, streaming.
20. **How would you test it?** API tests with a test client (done: upload, retrieval, refusal, errors), UI tests with Playwright (done), and a small evaluation set of question/answer pairs to tune threshold and prompts.

---

## 6. 10 Python questions

1. **List vs tuple?** List is mutable, tuple is immutable (and hashable if its items are).
2. **What is a decorator?** A function that wraps another function. `@app.get("/x")` registers a route; `@lru_cache` caches results (we use it to load the model once).
3. **`def` vs `async def`?** `async def` uses an event loop and must not block; blocking work belongs in plain `def` (FastAPI uses a thread pool).
4. **What is a virtual environment?** An isolated Python install per project so dependency versions don't clash (`python -m venv venv`).
5. **What are type hints?** Optional annotations (`list[str]`, `int | None`); not enforced by Python itself, but Pydantic/FastAPI use them for validation.
6. **`*args` and `**kwargs`?** Collect extra positional / keyword arguments. Unpacking: `[*history, msg]`.
7. **What is a generator / `yield`?** Produces values lazily, saving memory (useful for large files).
8. **What is a context manager (`with`)?** Guarantees cleanup (closing files, releasing the `Lock` in `registry.py`).
9. **How does exception handling work?** `try / except / finally`; catch specific exceptions; custom exceptions like `PDFProcessingError` give clean user messages.
10. **What is a dictionary comprehension / list comprehension?** `[doc for doc, dist in retrieved if dist <= T]` – compact filtering, used in `check_context`.

Bonus: *GIL* – only one thread runs Python bytecode at a time; I/O-bound or native-library work (like embeddings) still benefits from threads.

## 7. 10 RAG and LLM questions

1. **RAG vs fine-tuning?** RAG injects knowledge at query time (cheap, updatable, has citations). Fine-tuning changes model weights (good for style/format, poor for fast-changing facts).
2. **What is a token?** A piece of text (word or sub-word) the model reads; costs and limits are counted in tokens.
3. **What is a context window?** Maximum tokens (prompt + answer) the model can handle at once; that's why we send only top chunks.
4. **What is temperature?** Randomness control; low (0.2) = factual and consistent, high = creative.
5. **What is top-k retrieval?** Fetch the k most similar chunks (we use 4).
6. **What is MMR?** Maximal Marginal Relevance – picks relevant *and* diverse chunks to avoid duplicates.
7. **What is re-ranking?** A second, more accurate model re-orders the retrieved chunks before the LLM sees them.
8. **What is hybrid search?** Combine keyword (BM25) and vector search; good for exact names, IDs, codes.
9. **How do you evaluate a RAG system?** Retrieval quality (hit rate / recall@k) and answer quality (faithfulness, relevance), e.g. with RAGAS or a hand-made question set.
10. **What is prompt injection?** Malicious text inside a document tries to override instructions ("ignore the rules…"). Mitigate by clear system prompts, treating context as data, output checks and limited permissions.

## 8. 5 project-based questions

1. **Why did you choose RAG instead of sending the whole PDF to Gemini?** Large PDFs exceed limits or cost more; retrieval makes answers focused, cheaper and gives page-level citations; works across many PDFs.
2. **Show me where LangGraph is used and why.** `graph/workflow.py`: five nodes plus a conditional edge so that, with no relevant context, we skip the LLM. A linear chain would always call the LLM.
3. **What would break if two users upload files at the same time?** Files have unique ids and the registry uses a lock, so the files are safe; but all users share one collection (no per-user separation). I would add auth and per-user collections.
4. **A user says "the answer is wrong." How do you debug?** Check the logged distances and which chunks were retrieved (sources shown in UI), inspect chunk text, then tune chunk size, threshold, `TOP_K`, or the prompt.
5. **What is the first thing you would improve with one more week?** OCR for scanned PDFs and streaming answers; then re-ranking and an evaluation set.

---

## 9. Be honest and ready for these

- If asked "did you write all of this?": explain each file from section 3 in your own words; you can describe every decision above.
- If something fails in a live demo: check `.env` key, backend running on 8000, first-upload model download, and `RELEVANCE_THRESHOLD`.
- Don't claim: OCR, authentication, streaming, or that hallucination is eliminated. These are listed as limitations.

## 10. One-page cheat sheet

| Term | One line |
|---|---|
| Embedding | Text → numbers that capture meaning |
| Chunk | Small overlapping piece of a document |
| Vector DB | Finds nearest vectors fast (Chroma) |
| Retriever | Gets the top-k relevant chunks |
| RAG | Retrieve, then generate from retrieved text |
| LangChain | Toolbox of LLM building blocks |
| LangGraph | State + nodes + edges (+ branching) |
| Conditional edge | Router function chooses the next node |
| Hallucination | Confident but unsupported answer |
| Threshold | Cut-off that decides "relevant or not" |
