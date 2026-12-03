"""The LangGraph workflow (the "brain" of DocuMind AI).

START
  -> rewrite_question     (make follow-ups standalone)
  -> retrieve             (similarity search in ChromaDB)
  -> check_context        (keep only relevant chunks)
  -> [conditional edge]   relevant context available?
        YES -> generate_answer  (Gemini answers from context) -> END
        NO  -> insufficient_info (polite "not found" message)  -> END
"""
import logging

from langgraph.graph import END, START, StateGraph

from app.config import RELEVANCE_THRESHOLD
from app.graph.state import GraphState
from app.services import rag_service, vector_service

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------- NODES
# A node is a normal function: it receives the state and returns the fields to update.

def rewrite_question(state: GraphState) -> dict:
    """Node 1: for follow-up questions, rewrite into a standalone search query."""
    question = state["question"]
    history = state.get("history", [])
    if not history:
        return {"search_query": question}
    try:
        return {"search_query": rag_service.rewrite_with_history(question, history)}
    except Exception as error:  # if rewriting fails, just search with the original question
        logger.warning("Question rewrite failed, using original question: %s", error)
        return {"search_query": question}


def retrieve(state: GraphState) -> dict:
    """Node 2: find the most similar chunks across ALL uploaded PDFs."""
    results = vector_service.search(state["search_query"])
    return {"retrieved": results}


def check_context(state: GraphState) -> dict:
    """Node 3: keep only chunks that are close enough in meaning to the question."""
    retrieved = state.get("retrieved", [])
    for doc, distance in retrieved:
        logger.info(
            "distance=%.3f  %s p.%s", distance, doc.metadata["filename"], doc.metadata["page"]
        )
    relevant = [doc for doc, distance in retrieved if distance <= RELEVANCE_THRESHOLD]
    return {"relevant_docs": relevant, "found_context": len(relevant) > 0}


def generate_answer(state: GraphState) -> dict:
    """Node 4a: ask Gemini to answer from the relevant chunks."""
    docs = state["relevant_docs"]
    answer = rag_service.generate_answer(state["question"], docs, state.get("history", []))

    # Gemini says NOT_FOUND when the chunks do not really contain the answer.
    if answer.upper().startswith(rag_service.NOT_FOUND_MARKER) or not answer:
        return {"answer": rag_service.NOT_FOUND_ANSWER, "sources": [], "found_context": False}

    return {"answer": answer, "sources": rag_service.build_sources(docs)}


def insufficient_info(state: GraphState) -> dict:
    """Node 4b: no relevant context -> do NOT call Gemini, so it cannot hallucinate."""
    return {"answer": rag_service.NOT_FOUND_ANSWER, "sources": [], "found_context": False}


# ---------------------------------------------------------------- CONDITIONAL EDGE
def route_after_check(state: GraphState) -> str:
    """Return the NAME of the next node based on the state."""
    return "generate_answer" if state["found_context"] else "insufficient_info"


# ---------------------------------------------------------------- BUILD THE GRAPH
def build_graph():
    graph = StateGraph(GraphState)

    graph.add_node("rewrite_question", rewrite_question)
    graph.add_node("retrieve", retrieve)
    graph.add_node("check_context", check_context)
    graph.add_node("generate_answer", generate_answer)
    graph.add_node("insufficient_info", insufficient_info)

    graph.add_edge(START, "rewrite_question")
    graph.add_edge("rewrite_question", "retrieve")
    graph.add_edge("retrieve", "check_context")
    graph.add_conditional_edges(
        "check_context",
        route_after_check,
        {"generate_answer": "generate_answer", "insufficient_info": "insufficient_info"},
    )
    graph.add_edge("generate_answer", END)
    graph.add_edge("insufficient_info", END)

    return graph.compile()


# Compile once when the server starts
rag_graph = build_graph()


def run_workflow(question: str, history: list[dict]) -> dict:
    """Run the graph and return the final state."""
    return rag_graph.invoke({"question": question, "history": history})
