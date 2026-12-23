"""
Configuration and environment settings for LegalEase AI.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_DIR = BASE_DIR / "frontend"
UPLOAD_DIR = BACKEND_DIR / "uploads"
VECTOR_DIR = BACKEND_DIR / "vector_store"
SAMPLE_DIR = BASE_DIR / "sample_docs"
DB_PATH = BACKEND_DIR / "legalease.db"

# Ensure runtime directories exist
for _dir in (UPLOAD_DIR, VECTOR_DIR, SAMPLE_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# Load .env from project root if present
load_dotenv(BASE_DIR / ".env")

APP_NAME = "LegalEase AI"
APP_VERSION = "1.1.0"
ANALYSIS_ENGINE_VERSION = "2.2-verified"

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
SECRET_KEY = os.getenv("SECRET_KEY", "legalease-dev-secret-change-in-production-2026")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "15"))

# Supported upload extensions
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".tif", ".pdf"}

# LLM configuration (supports OpenAI, OpenRouter, or Google Gemini)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
OPENAI_VISION_MODEL = os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini").strip()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini").strip()
OPENROUTER_VISION_MODEL = os.getenv("OPENROUTER_VISION_MODEL", "openai/gpt-4o-mini").strip()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()

TESSERACT_CMD = os.getenv("TESSERACT_CMD", "").strip()

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2").strip()
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "900"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "180"))
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "4"))
RAG_MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.22"))

# Multilingual architecture: English active initially; ready for Indian languages
SUPPORTED_LANGUAGES: List[Dict[str, object]] = [
    {"code": "en", "name": "English", "native_name": "English", "status": "active", "requires_llm": False},
    {"code": "hi", "name": "Hindi", "native_name": "हिन्दी", "status": "llm_ready", "requires_llm": True},
    {"code": "ta", "name": "Tamil", "native_name": "தமிழ்", "status": "llm_ready", "requires_llm": True},
    {"code": "te", "name": "Telugu", "native_name": "తెలుగు", "status": "llm_ready", "requires_llm": True},
    {"code": "kn", "name": "Kannada", "native_name": "ಕನ್ನಡ", "status": "llm_ready", "requires_llm": True},
    {"code": "ml", "name": "Malayalam", "native_name": "മലയാളം", "status": "llm_ready", "requires_llm": True},
    {"code": "mr", "name": "Marathi", "native_name": "मराठी", "status": "llm_ready", "requires_llm": True},
    {"code": "bn", "name": "Bengali", "native_name": "বাংলা", "status": "llm_ready", "requires_llm": True},
    {"code": "gu", "name": "Gujarati", "native_name": "ગુજરાતી", "status": "llm_ready", "requires_llm": True},
]

LEGAL_DISCLAIMER = (
    "LegalEase AI provides simplified explanations for informational purposes only. "
    "It does not replace professional legal advice. Consult a qualified lawyer before "
    "making important legal decisions."
)


def get_active_llm_provider() -> str:
    """Return active LLM provider name or 'demo' if no API key is configured."""
    if OPENAI_API_KEY:
        return "openai"
    if OPENROUTER_API_KEY:
        return "openrouter"
    if GEMINI_API_KEY:
        return "gemini"
    return "demo"
