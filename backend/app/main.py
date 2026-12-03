"""FastAPI entry point. Run with: uvicorn app.main:app --reload --port 8000"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import chat, upload

# Show INFO logs (we print retrieval distances to help tune RELEVANCE_THRESHOLD)
logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(name)s: %(message)s")

app = FastAPI(title="DocuMind AI", version="1.0.0")

# Allow the React dev server (Vite runs on port 5173) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router)
app.include_router(chat.router)


@app.get("/api/health")
def health_check():
    """Simple endpoint to confirm the backend is running."""
    return {"status": "ok", "app": "DocuMind AI"}
