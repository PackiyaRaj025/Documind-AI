"""PDF reading and chunking.

WHAT: Turns a PDF file into small text chunks (LangChain Document objects).
WHY:  LLMs and embedding models work best on small pieces of text, not 100-page files.
HOW:  PyPDF reads page by page -> we split each page's text -> every chunk remembers
      its filename and page number (metadata) so we can cite it later.
"""
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.config import CHUNK_OVERLAP, CHUNK_SIZE


class PDFProcessingError(Exception):
    """Raised with a user-friendly message when a PDF cannot be processed."""


def extract_pages(file_path: Path) -> list[tuple[int, str]]:
    """Return a list of (page_number, text). Page numbers start at 1."""
    try:
        reader = PdfReader(str(file_path))
        if reader.is_encrypted:
            raise PDFProcessingError("PDF is password protected.")
        pages = []
        for index, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:  # skip blank pages
                pages.append((index, text))
    except PDFProcessingError:
        raise
    except (PdfReadError, ValueError, OSError) as error:
        raise PDFProcessingError(f"Could not read PDF: {error}") from error

    if not pages:
        raise PDFProcessingError(
            "No text found. The PDF may be empty or a scanned image (OCR is not supported)."
        )
    return pages


def split_into_chunks(pages: list[tuple[int, str]], doc_id: str, filename: str) -> list[Document]:
    """Split page text into overlapping chunks and attach metadata."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    chunks: list[Document] = []
    for page_number, text in pages:
        for piece in splitter.split_text(text):
            chunks.append(
                Document(
                    page_content=piece,
                    metadata={"doc_id": doc_id, "filename": filename, "page": page_number},
                )
            )
    return chunks


def process_pdf(file_path: Path, doc_id: str, filename: str) -> tuple[list[Document], int]:
    """Full pipeline for one PDF. Returns (chunks, number_of_pages_with_text)."""
    pages = extract_pages(file_path)
    return split_into_chunks(pages, doc_id, filename), len(pages)
