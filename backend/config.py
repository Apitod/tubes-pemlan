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


def masked_secret() -> str:
    if not SECRET_TOKEN:
        return "(belum diatur)"
    if len(SECRET_TOKEN) <= 4:
        return "****"
    return "****" + SECRET_TOKEN[-4:]
