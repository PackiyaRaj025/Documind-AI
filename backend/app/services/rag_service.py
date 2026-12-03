"""Everything that talks to Gemini.

WHAT: Builds prompts, calls Gemini, and prepares source citations.
WHY:  Keeps LLM code in one place so the graph nodes stay short and readable.
HOW:  RAG = take the chunks ChromaDB found, paste them into the prompt as CONTEXT,
      and tell Gemini to answer only from that context.
"""
import logging
from functools import lru_cache

from langchain_core.documents import Document
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import GEMINI_MODEL, GOOGLE_API_KEY, MAX_HISTORY_MESSAGES
from app.services import vector_service

logger = logging.getLogger(__name__)

# If the context does not contain the answer, Gemini must reply with exactly this word.
NOT_FOUND_MARKER = "NOT_FOUND"

NOT_FOUND_ANSWER = (
    "I couldn't find enough information about that in your uploaded documents. "
    "Try rephrasing the question, or upload a document that covers this topic."
)

ANSWER_SYSTEM_PROMPT = f"""You are DocuMind AI, an assistant that answers questions about the user's PDF documents.

Rules:
1. Use ONLY the CONTEXT below. Never use outside knowledge.
2. If the context does not contain the answer, reply with exactly: {NOT_FOUND_MARKER}
3. Be clear and concise. Use short paragraphs or bullet points.
4. When useful, mention the file name and page, for example (report.pdf, page 3).
5. Never invent facts, numbers or quotes.

CONTEXT:
"""


class MissingAPIKeyError(Exception):
    """Raised when GOOGLE_API_KEY is not configured."""


@lru_cache(maxsize=1)
def get_llm() -> ChatGoogleGenerativeAI:
    """Create the Gemini client once and reuse it."""
    if not GOOGLE_API_KEY:
        raise MissingAPIKeyError("GOOGLE_API_KEY is missing. Add it to backend/.env and restart.")
    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        google_api_key=GOOGLE_API_KEY,
        temperature=0.2,  # low = more factual, less creative
    )


def _reply_text(message: BaseMessage) -> str:
    """Gemini may return a plain string or a list of content parts. Always give back text."""
    content = message.content
    if isinstance(content, str):
        return content.strip()
    parts = []
    for part in content:
        if isinstance(part, str):
            parts.append(part)
        elif isinstance(part, dict) and part.get("type") == "text":
            parts.append(part.get("text", ""))
    return "".join(parts).strip()


def _history_to_messages(history: list[dict]) -> list[BaseMessage]:
    """Convert [{'role','content'}] from the frontend into LangChain message objects."""
    messages: list[BaseMessage] = []
    for item in history[-MAX_HISTORY_MESSAGES:]:
        if item["role"] == "user":
            messages.append(HumanMessage(content=item["content"]))
        else:
            messages.append(AIMessage(content=item["content"]))
    return messages


def format_context(docs: list[Document]) -> str:
    """Join chunks into one block, labelling each with its file and page."""
    blocks = []
    for doc in docs:
        label = f"[Source: {doc.metadata['filename']}, page {doc.metadata['page']}]"
        blocks.append(f"{label}\n{doc.page_content}")
    return "\n\n---\n\n".join(blocks)


def build_sources(docs: list[Document]) -> list[dict]:
    """Unique (filename, page) citations with a short text preview."""
    sources, seen = [], set()
    for doc in docs:
        key = (doc.metadata["filename"], doc.metadata["page"])
        if key in seen:
            continue
        seen.add(key)
        snippet = " ".join(doc.page_content.split())[:200]
        sources.append({"filename": key[0], "page": key[1], "snippet": snippet})
    return sources


def rewrite_with_history(question: str, history: list[dict]) -> str:
    """Turn a follow-up like 'what about sick leave?' into a standalone search query."""
    messages = [
        SystemMessage(
            content=(
                "Rewrite the user's last question as a single standalone question that can be "
                "understood without the chat history. Return ONLY the rewritten question. "
                "If it is already standalone, return it unchanged."
            )
        ),
        *_history_to_messages(history),
        HumanMessage(content=question),
    ]
    rewritten = _reply_text(get_llm().invoke(messages))
    return rewritten or question


def generate_answer(question: str, docs: list[Document], history: list[dict]) -> str:
    """Ask Gemini to answer using ONLY the retrieved chunks."""
    messages = [
        SystemMessage(content=ANSWER_SYSTEM_PROMPT + format_context(docs)),
        *_history_to_messages(history),
        HumanMessage(content=question),
    ]
    return _reply_text(get_llm().invoke(messages))


def summarize_document(doc_id: str, max_chars: int = 12000) -> str:
    """Summarize one PDF from its stored chunks (first ~12,000 characters)."""
    chunks = vector_service.get_document_chunks(doc_id)
    text = "\n".join(chunk.page_content for chunk in chunks)[:max_chars]
    messages = [
        SystemMessage(
            content=(
                "Summarize the document below in 4 to 6 short bullet points. "
                "Use only the given text."
            )
        ),
        HumanMessage(content=text),
    ]
    return _reply_text(get_llm().invoke(messages))
