"""
config.py — Central Configuration for FDA RAG System
=====================================================
All application settings are managed here.
We use environment variables so that sensitive info (passwords, API keys)
never gets hardcoded into source code.

BEGINNER NOTE:
  - os.getenv("KEY", "default") reads an environment variable named KEY
  - If KEY is not set, it returns "default"
  - We store secrets in a .env file (never commit this to Git!)
"""

import os
from dotenv import load_dotenv

# Load the .env file into environment variables automatically
load_dotenv()

# ─────────────────────────────────────────────
# DATABASE SETTINGS
# ─────────────────────────────────────────────
DB_CONFIG = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     int(os.getenv("DB_PORT", "5432")),
    "database": os.getenv("DB_NAME",     "fda_rag_db"),
    "user":     os.getenv("DB_USER",     "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}

# ─────────────────────────────────────────────
# EMBEDDING MODEL SETTINGS
# ─────────────────────────────────────────────
# We use a FREE local model — no API key needed!
# all-MiniLM-L6-v2 is small (80MB) but very accurate
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
EMBEDDING_DIM   = 384   # This model produces 384-dimensional vectors

# ─────────────────────────────────────────────
# CHUNKING SETTINGS
# ─────────────────────────────────────────────
# When we split documents into chunks for search:
CHUNK_SIZE    = int(os.getenv("CHUNK_SIZE",    "500"))   # words per chunk
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))    # words to overlap between chunks

# ─────────────────────────────────────────────
# RETRIEVAL SETTINGS
# ─────────────────────────────────────────────
TOP_K_RESULTS    = int(os.getenv("TOP_K",          "5"))    # How many chunks to retrieve
SIMILARITY_THRESHOLD = float(os.getenv("SIM_THRESHOLD", "0.3"))  # Minimum similarity score

# ─────────────────────────────────────────────
# LLM SETTINGS
# ─────────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL   = os.getenv("OPENAI_MODEL",   "gpt-3.5-turbo")
# If no API key, we use a smart fallback that still produces useful answers
USE_MOCK_LLM   = (OPENAI_API_KEY == "")

# ─────────────────────────────────────────────
# APP SETTINGS
# ─────────────────────────────────────────────
APP_NAME    = "FDA RAG Intelligence System"
APP_VERSION = "1.0.0"
APP_EMOJI   = "⚕️"

# FDA regulatory categories for analytics
FDA_CATEGORIES = [
    "510(k) Clearance",
    "PMA Approval",
    "GMP / Quality Systems",
    "Clinical Trials",
    "Labeling Requirements",
    "Drug Approval (NDA/ANDA)",
    "Biologics (BLA)",
    "Software as Medical Device",
    "Post-Market Surveillance",
    "General Regulatory",
]
