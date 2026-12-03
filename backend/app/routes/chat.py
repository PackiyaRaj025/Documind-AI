"""Chat and summarize endpoints.

POST /api/chat                          -> ask a question (runs the LangGraph workflow)
POST /api/documents/{doc_id}/summarize  -> short summary of one PDF
"""
import logging
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.config import GOOGLE_API_KEY
from app.graph.workflow import run_workflow
from app.services import rag_service, registry

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    question: str = Field(max_length=2000)
    history: list[ChatMessage] = []

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Question cannot be empty.")
        return value


class Source(BaseModel):
    filename: str
    page: int
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]
    found_context: bool


class SummaryResponse(BaseModel):
    doc_id: str
    summary: str


def _require_api_key() -> None:
    if not GOOGLE_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="GOOGLE_API_KEY is missing. Add it to backend/.env and restart the server.",
        )


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    _require_api_key()
    if not registry.list_documents():
        raise HTTPException(status_code=400, detail="Please upload at least one PDF first.")

    history = [message.model_dump() for message in request.history]
    try:
        state = run_workflow(request.question, history)
    except rag_service.MissingAPIKeyError as error:
        raise HTTPException(status_code=503, detail=str(error))
    except Exception as error:
        logger.exception("Workflow failed")
        raise HTTPException(status_code=502, detail=f"The AI service failed: {error}")

    return ChatResponse(
        answer=state["answer"],
        sources=state.get("sources", []),
        found_context=state.get("found_context", False),
    )


@router.post("/documents/{doc_id}/summarize", response_model=SummaryResponse)
def summarize(doc_id: str):
    _require_api_key()
    if registry.get_document(doc_id) is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    try:
        summary = rag_service.summarize_document(doc_id)
    except rag_service.MissingAPIKeyError as error:
        raise HTTPException(status_code=503, detail=str(error))
    except Exception as error:
        logger.exception("Summarize failed")
        raise HTTPException(status_code=502, detail=f"The AI service failed: {error}")
    return SummaryResponse(doc_id=doc_id, summary=summary)
