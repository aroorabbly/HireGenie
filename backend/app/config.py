"""
config.py — Loads environment variables and provides centralized config.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the backend directory
BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
load_dotenv(BASE_DIR / ".env")

# ── API Keys ──────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "")

# ── LLM Provider ──────────────────────────────────────────────────────────────
# "groq" | "anthropic" | "openai"
LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq")

# ── LLM Models ────────────────────────────────────────────────────────────────
# Small/cheap model for intent routing classification
ROUTING_MODEL: str = os.getenv("ROUTING_MODEL", "llama-3.1-8b-instant")
# Capable model for generation, screening justification
GENERATION_MODEL: str = os.getenv("GENERATION_MODEL", "llama-3.3-70b-versatile")

# ── RAG / Vector Store ────────────────────────────────────────────────────────
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", str(BASE_DIR / "chroma_db"))
CHROMA_COLLECTION_NAME: str = os.getenv("CHROMA_COLLECTION_NAME", "resumes")
# Top-k candidates to retrieve in RAG screening
SCREEN_TOP_K: int = int(os.getenv("SCREEN_TOP_K", "5"))

# ── Scoring Thresholds ────────────────────────────────────────────────────────
SKILL_WEIGHT: float = float(os.getenv("SKILL_WEIGHT", "0.7"))
EXPERIENCE_WEIGHT: float = float(os.getenv("EXPERIENCE_WEIGHT", "0.3"))

# ── Tavily Search ─────────────────────────────────────────────────────────────
TAVILY_MAX_RESULTS: int = int(os.getenv("TAVILY_MAX_RESULTS", "5"))

# ── LLM Call Settings ─────────────────────────────────────────────────────────
LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "4096"))
LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.1"))

# ── Data Paths ────────────────────────────────────────────────────────────────
DATA_DIR: Path = BASE_DIR / "app" / "data"
SAMPLE_JD_PATH: Path = DATA_DIR / "sample_jd.txt"
RESUMES_DIR: Path = DATA_DIR / "resumes"


def validate_config() -> list[str]:
    """Return list of missing critical config items."""
    warnings = []
    if LLM_PROVIDER == "groq" and not GROQ_API_KEY:
        warnings.append("GROQ_API_KEY is not set — LLM calls will fail.")
    elif LLM_PROVIDER == "anthropic" and not ANTHROPIC_API_KEY:
        warnings.append("ANTHROPIC_API_KEY is not set — LLM calls will fail.")
    elif LLM_PROVIDER == "gemini" and not GEMINI_API_KEY:
        warnings.append("GEMINI_API_KEY is not set — LLM calls will fail.")
    if not TAVILY_API_KEY:
        warnings.append("TAVILY_API_KEY is not set — LIVE_LOOKUP intent will fail.")
    return warnings
