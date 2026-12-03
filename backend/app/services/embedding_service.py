"""Embeddings with Hugging Face sentence-transformers.

WHAT: Converts text into a list of numbers (a vector) that captures its MEANING.
WHY:  Similar meanings -> similar vectors, so we can search by meaning, not just keywords.
HOW:  The model runs locally on your computer (free, no API key). It downloads once
      (~90 MB) the first time and is cached after that.
"""
from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings

from app.config import EMBEDDING_MODEL


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    """Load the model only once and reuse it (loading is slow)."""
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        encode_kwargs={"normalize_embeddings": True},  # needed for cosine similarity
    )
