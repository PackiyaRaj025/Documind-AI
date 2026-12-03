"""ChromaDB vector store.

WHAT: A database that stores chunk text + its embedding vector + metadata.
WHY:  Lets us quickly find the chunks closest in meaning to a question.
HOW:  All PDFs share ONE collection. Each chunk has a doc_id, so we can delete one
      PDF's chunks later, and search across all PDFs together.
"""
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.config import CHROMA_DIR, TOP_K
from app.services.embedding_service import get_embeddings


@lru_cache(maxsize=1)
def get_vectorstore() -> Chroma:
    return Chroma(
        collection_name="documind",
        embedding_function=get_embeddings(),
        persist_directory=str(CHROMA_DIR),
        # cosine distance: 0 = identical meaning, bigger = less related
        collection_metadata={"hnsw:space": "cosine"},
    )


def add_chunks(chunks: list[Document]) -> None:
    """Embed the chunks and store them."""
    get_vectorstore().add_documents(chunks)


def delete_document_chunks(doc_id: str) -> None:
    """Remove every chunk that belongs to one PDF."""
    get_vectorstore().delete(where={"doc_id": doc_id})


def get_document_chunks(doc_id: str) -> list[Document]:
    """Return all chunks of ONE pdf in page order (used for summarizing)."""
    data = get_vectorstore().get(where={"doc_id": doc_id}, include=["documents", "metadatas"])
    pairs = zip(data["documents"], data["metadatas"])
    ordered = sorted(pairs, key=lambda pair: pair[1].get("page", 0))
    return [Document(page_content=text, metadata=meta) for text, meta in ordered]


def search(question: str, k: int = TOP_K) -> list[tuple[Document, float]]:
    """Similarity search across ALL uploaded PDFs.

    Returns (chunk, distance) pairs. Lower distance = more relevant.
    Returns an empty list when nothing has been uploaded yet.
    """
    store = get_vectorstore()
    if store._collection.count() == 0:
        return []
    return store.similarity_search_with_score(question, k=k)
