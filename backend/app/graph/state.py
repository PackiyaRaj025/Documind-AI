"""The LangGraph STATE.

WHAT: A shared "notebook" that every node in the workflow can read and write.
WHY:  Nodes do not call each other directly. Each node reads the notebook, does its
      job, and returns the fields it wants to update. LangGraph merges them.
"""
from typing import TypedDict

from langchain_core.documents import Document


class GraphState(TypedDict, total=False):
    # ---- inputs (set before the graph starts) ----
    question: str            # what the user typed
    history: list[dict]      # earlier messages: [{"role": "user"|"assistant", "content": "..."}]

    # ---- filled in by nodes ----
    search_query: str                         # standalone version of the question
    retrieved: list[tuple[Document, float]]   # (chunk, distance) from ChromaDB
    relevant_docs: list[Document]             # chunks that passed the relevance check
    found_context: bool                       # True if we have usable context

    # ---- outputs ----
    answer: str
    sources: list[dict]      # [{"filename", "page", "snippet"}]
