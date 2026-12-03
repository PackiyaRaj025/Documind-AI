"""A tiny JSON file that remembers which PDFs were uploaded.

WHY: The frontend needs a document list (name, pages, chunks, status) after a page
     refresh. ChromaDB stores chunks, not this summary, so we keep a simple JSON file.
"""
import json
from threading import Lock

from app.config import UPLOAD_DIR

REGISTRY_FILE = UPLOAD_DIR / "documents.json"
_lock = Lock()  # prevents two requests writing the file at the same time


def _read() -> dict:
    if not REGISTRY_FILE.exists():
        return {}
    try:
        return json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def list_documents() -> list[dict]:
    with _lock:
        return list(_read().values())


def get_document(doc_id: str) -> dict | None:
    with _lock:
        return _read().get(doc_id)


def save_document(record: dict) -> None:
    with _lock:
        data = _read()
        data[record["doc_id"]] = record
        REGISTRY_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def remove_document(doc_id: str) -> None:
    with _lock:
        data = _read()
        data.pop(doc_id, None)
        REGISTRY_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
