"""Central configuration. All settings are read from environment variables (.env file)."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load variables from backend/.env
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "20"))

# Folders for uploaded PDFs and the ChromaDB database
UPLOAD_DIR = BASE_DIR / "uploads"
CHROMA_DIR = BASE_DIR / "chroma_db"
UPLOAD_DIR.mkdir(exist_ok=True)
CHROMA_DIR.mkdir(exist_ok=True)

# Chunking settings
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150

# Retrieval settings
TOP_K = 4

# Chroma returns a cosine DISTANCE (0 = same meaning, 2 = opposite).
# Chunks with distance ABOVE this number are treated as "not relevant".
# Lower = stricter. If good questions get rejected, raise it (e.g. 0.9).
# If unrelated questions still get answers, lower it (e.g. 0.7).
RELEVANCE_THRESHOLD = float(os.getenv("RELEVANCE_THRESHOLD", "0.8"))

# How many previous chat messages we send to the LLM for follow-up questions
MAX_HISTORY_MESSAGES = 6
