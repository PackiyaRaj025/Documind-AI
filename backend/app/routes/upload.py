"""Upload / list / delete endpoints for PDFs.

POST   /api/upload              -> upload one or more PDFs (form field name: "files")
GET    /api/documents           -> list uploaded PDFs
DELETE /api/documents/{doc_id}  -> remove a PDF and its chunks
"""
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.config import MAX_FILE_SIZE_MB, UPLOAD_DIR
from app.services import registry
from app.services.pdf_service import PDFProcessingError, process_pdf
from app.services.vector_service import add_chunks, delete_document_chunks

router = APIRouter(prefix="/api", tags=["documents"])


class DocumentInfo(BaseModel):
    doc_id: str
    filename: str
    pages: int
    chunks: int
    status: str  # "ready"
    uploaded_at: str


class UploadResult(BaseModel):
    filename: str
    success: bool
    error: str | None = None
    document: DocumentInfo | None = None


class UploadResponse(BaseModel):
    results: list[UploadResult]


def _process_one_file(upload: UploadFile) -> UploadResult:
    """Validate, save, chunk, embed and store ONE pdf. Never raises: errors go in the result."""
    filename = upload.filename or "unnamed.pdf"

    # 1. Validate type
    if not filename.lower().endswith(".pdf"):
        return UploadResult(filename=filename, success=False, error="Only PDF files are allowed.")

    # 2. Read bytes and validate size + real PDF header
    content = upload.file.read()
    if len(content) == 0:
        return UploadResult(filename=filename, success=False, error="File is empty.")
    if len(content) > MAX_FILE_SIZE_MB * 1024 * 1024:
        return UploadResult(
            filename=filename, success=False, error=f"File is larger than {MAX_FILE_SIZE_MB} MB."
        )
    if not content.startswith(b"%PDF"):
        return UploadResult(filename=filename, success=False, error="File is not a valid PDF.")

    # 3. Save to disk under a unique id (so two files with the same name don't clash)
    doc_id = uuid.uuid4().hex
    saved_path: Path = UPLOAD_DIR / f"{doc_id}.pdf"
    saved_path.write_bytes(content)

    try:
        # 4. Extract text + split into chunks
        chunks, pages = process_pdf(saved_path, doc_id, filename)
        # 5. Embed + store in ChromaDB
        add_chunks(chunks)
    except PDFProcessingError as error:
        saved_path.unlink(missing_ok=True)
        return UploadResult(filename=filename, success=False, error=str(error))
    except Exception as error:  # embedding/DB failure
        saved_path.unlink(missing_ok=True)
        delete_document_chunks(doc_id)
        return UploadResult(filename=filename, success=False, error=f"Processing failed: {error}")

    record = {
        "doc_id": doc_id,
        "filename": filename,
        "pages": pages,
        "chunks": len(chunks),
        "status": "ready",
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
    }
    registry.save_document(record)
    return UploadResult(filename=filename, success=True, document=DocumentInfo(**record))


# Plain "def" (not async): FastAPI runs it in a thread, so heavy embedding work
# does not freeze the server.
@router.post("/upload", response_model=UploadResponse)
def upload_pdfs(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files received.")
    return UploadResponse(results=[_process_one_file(f) for f in files])


@router.get("/documents", response_model=list[DocumentInfo])
def get_documents():
    return registry.list_documents()


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str):
    if registry.get_document(doc_id) is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    delete_document_chunks(doc_id)
    (UPLOAD_DIR / f"{doc_id}.pdf").unlink(missing_ok=True)
    registry.remove_document(doc_id)
    return {"deleted": doc_id}
