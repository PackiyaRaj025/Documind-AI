# DocuMind AI – Intelligent Multi-PDF Chatbot (RAG + LangGraph)

Upload several PDFs and ask questions about them. DocuMind AI finds the most relevant passages,
sends them to Google Gemini, and answers **only from your documents**, with the file name and
page number of every source.

## Features

- Upload **multiple PDFs** (drag & drop), with type and size validation and progress/status messages
- Remove documents, see the document count, **summarize** any document
- PDF text extraction with **page numbers**, chunking with `RecursiveCharacterTextSplitter`
- Local **Hugging Face embeddings** stored in **ChromaDB** (one collection, all PDFs searched together)
- A real **LangGraph** workflow (nodes + conditional edge) that refuses unsupported questions
- Chat with **follow-up questions**, source citations, example questions, clear-chat button
- Handles invalid PDFs, empty/scanned PDFs, missing API key and Gemini failures with clear messages

## Tech stack (pinned versions are in the dependency files)

| Layer | Tools |
|---|---|
| Frontend | React 19, Vite, JavaScript, Tailwind CSS v4, Axios, Lucide React |
| Backend | Python 3.10+, FastAPI, Uvicorn, Pydantic |
| AI / RAG | LangChain 1.x, LangGraph 1.x, Google Gemini (`langchain-google-genai`), Hugging Face `sentence-transformers/all-MiniLM-L6-v2`, ChromaDB, PyPDF |

## Architecture

```
React Frontend (Axios)
        ↓  HTTP / JSON
FastAPI Backend
        ↓
LangGraph Workflow
        ↓
ChromaDB similarity search (LangChain vector store)
        ↓
Relevant chunks  ──►  Google Gemini
        ↓
Answer + Source citations
        ↓
React Chat Interface
```

### The LangGraph workflow (`backend/app/graph/workflow.py`)

```
START → rewrite_question → retrieve → check_context ──► generate_answer ──► END
                                            │ (conditional edge)
                                            └────────► insufficient_info ─► END
```

| Node | Job |
|---|---|
| `rewrite_question` | Turns a follow-up ("what about sick leave?") into a standalone search query using chat history |
| `retrieve` | Similarity search in ChromaDB across all PDFs (top 4 chunks) |
| `check_context` | Keeps only chunks whose cosine distance ≤ `RELEVANCE_THRESHOLD` |
| `generate_answer` | Gemini answers using only the chunks; replies `NOT_FOUND` if they don't contain the answer |
| `insufficient_info` | No relevant chunks → returns a polite message **without calling Gemini** |

## Folder structure

```
documind-ai/
├── frontend/
│   └── src/
│       ├── components/   Sidebar, UploadBox, DocumentList, ChatWindow, MessageBubble,
│       │                 SourceList, ChatInput
│       ├── pages/        Dashboard.jsx  (owns all state)
│       ├── services/     api.js         (all Axios calls)
│       ├── App.jsx, main.jsx, index.css
├── backend/
│   ├── app/
│   │   ├── main.py, config.py
│   │   ├── routes/       upload.py, chat.py
│   │   ├── services/     pdf_service.py, embedding_service.py, vector_service.py,
│   │   │                 rag_service.py, registry.py
│   │   └── graph/        state.py, workflow.py
│   ├── requirements.txt
│   └── .env.example
├── INTERVIEW_PREP.md
└── README.md
```

## Installation and running

You need **Python 3.10+**, **Node.js 18+** and a free **Gemini API key**
(https://aistudio.google.com/app/apikey).

### 1. Backend (Terminal 1)

```bash
cd backend
python -m venv venv
# Windows:   venv\Scripts\activate
# Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env
# Open .env and set GOOGLE_API_KEY=your_key
uvicorn app.main:app --reload --port 8000
```

The first install takes a few minutes (PyTorch). The **first PDF upload is slow** because the
embedding model (~90 MB) downloads once; later uploads are fast.

### 2. Frontend (Terminal 2)

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. API docs (Swagger): http://localhost:8000/docs

### Environment variables (`backend/.env`)

| Variable | Default | Meaning |
|---|---|---|
| `GOOGLE_API_KEY` | – (required) | Your Gemini API key. Never commit `.env`. |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name. If you get a "model not found" error, pick a current name from https://ai.google.dev/gemini-api/docs/models |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Hugging Face embedding model |
| `MAX_FILE_SIZE_MB` | `20` | Max size per PDF (frontend limit is also 20 in `Dashboard.jsx`) |
| `RELEVANCE_THRESHOLD` | `0.8` | Cosine-distance cut-off. Raise it if good questions get "not found"; lower it if unrelated questions still get answers. |

Optional `frontend/.env`: `VITE_API_URL=http://localhost:8000/api`

## API endpoints

| Method | URL | Body / Response |
|---|---|---|
| GET | `/api/health` | `{status, app}` |
| POST | `/api/upload` | form field `files` (many) → `{results:[{filename, success, error, document}]}` |
| GET | `/api/documents` | `[{doc_id, filename, pages, chunks, status, uploaded_at}]` |
| DELETE | `/api/documents/{doc_id}` | `{deleted}` |
| POST | `/api/documents/{doc_id}/summarize` | `{doc_id, summary}` |
| POST | `/api/chat` | `{question, history:[{role, content}]}` → `{answer, sources:[{filename, page, snippet}], found_context}` |

## Sample test questions

Create or use any 2 PDFs (for example a company policy and a research paper), then try:

1. **Relevant:** "What does the document say about [a topic that is in your PDF]?"
2. **Specific fact:** "How many days of leave are allowed?" → answer with `file.pdf · p.N`
3. **Follow-up:** after Q2, ask "What about sick leave?" (needs the chat history)
4. **Across documents:** a question that touches topics from both PDFs → sources from both files
5. **Unsupported:** "Who won the cricket world cup?" → "I couldn't find enough information…"
6. **Summary:** click **Summarize** on a document in the sidebar

## How it was tested

- Backend API tests: multi-upload, invalid/empty/fake PDFs, retrieval across PDFs, delete, chat
  (relevant, irrelevant, follow-up, multi-document, model says `NOT_FOUND`, missing API key,
  Gemini failure), summarize.
- Browser end-to-end test (Playwright) of the full UI: upload, errors, chat, citations, summarize,
  clear chat, delete, refresh persistence, mobile layout.
- **Important:** the automated tests ran in an environment with no internet access, so the Hugging
  Face model and Gemini were replaced by small local stand-ins. The real model and Gemini were
  **not** exercised there. Run the sample questions above on your machine and, if needed, tune
  `RELEVANCE_THRESHOLD` (the backend logs every retrieved chunk's distance).

## Limitations

- **Scanned (image-only) PDFs** are rejected: there is no OCR.
- Chat history lives in the browser; refreshing the page clears the conversation (documents stay).
- No user accounts: all uploaded documents are shared by everyone using this server.
- Retrieval uses plain similarity search; tables, charts and images inside PDFs are not understood.
- The relevance threshold is a simple fixed number; it may need tuning per embedding model.
- Summaries use only the first ~12,000 characters of a document.
- One local ChromaDB folder, suitable for demos, not heavy production use.

## Future improvements

- OCR for scanned PDFs; support for DOCX/TXT/web pages
- Streaming answers (token by token)
- Re-ranking and hybrid (keyword + vector) search; MMR for more diverse chunks
- Persist conversations; user login and per-user document collections
- Map-reduce summarization for long documents
- Docker deployment and automated tests in CI
- Evaluation of answer quality (e.g. RAGAS)

## Troubleshooting

| Problem | Fix |
|---|---|
| "Cannot reach the backend" in the UI | Start uvicorn on port 8000; check CORS origin is `http://localhost:5173` |
| "GOOGLE_API_KEY is missing" | Create `backend/.env` from `.env.example`, add key, restart uvicorn |
| Gemini "model not found" / 404 | Change `GEMINI_MODEL` in `.env` to a current model name |
| Gemini 429 / quota | Free-tier limit; wait a minute or use a different model |
| First upload takes very long | Embedding model is downloading once (needs internet) |
| Good questions return "couldn't find…" | Increase `RELEVANCE_THRESHOLD` (e.g. 0.9) |
| Unrelated questions still get answers | Decrease `RELEVANCE_THRESHOLD` (e.g. 0.7) |
