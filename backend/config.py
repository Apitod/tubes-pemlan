"""Konfigurasi aplikasi dari .env (aman, tidak expose SECRET_TOKEN)."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = os.getenv("APP_NAME", "JelajahNusantara")
SECRET_TOKEN = os.getenv("SECRET_TOKEN", "")
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "application.json"

# --- Asisten Wisata Nusantara (RAG) — OpenCode Go API ---
OPENCODE_GO_API_KEY = os.getenv("OPENCODE_GO_API_KEY", "")
OPENCODE_GO_BASE_URL = os.getenv("OPENCODE_GO_BASE_URL", "https://opencode.ai/inference/go").rstrip("/")
OPENCODE_GO_MODEL = os.getenv("OPENCODE_GO_MODEL", "glm-5.3-fast")
OPENCODE_GO_EMBED_MODEL = os.getenv("OPENCODE_GO_EMBED_MODEL", "text-embedding-3-small")
ASSISTANT_TOP_K = int(os.getenv("ASSISTANT_TOP_K", "4"))
ASSISTANT_MIN_SCORE = float(os.getenv("ASSISTANT_MIN_SCORE", "0.28"))
ASSISTANT_INDEX_CACHE = LOG_DIR / "assistant_index.json"
ASSISTANT_KNOWLEDGE_DIR = BASE_DIR / "backend" / "assistant" / "knowledge"


def masked_secret() -> str:
    if not SECRET_TOKEN:
        return "(belum diatur)"
    if len(SECRET_TOKEN) <= 4:
        return "****"
    return "****" + SECRET_TOKEN[-4:]
