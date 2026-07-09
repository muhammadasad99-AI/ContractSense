"""
config.py
Central configuration for the AI-Powered Contract & Legal Document Risk Analyzer.
Reads secrets from Streamlit secrets.toml (for Streamlit Cloud) or .env (for local dev).
"""

import os

try:
    import streamlit as st
    _HAS_STREAMLIT_SECRETS = True
except Exception:
    _HAS_STREAMLIT_SECRETS = False


def get_secret(key: str, default: str = "") -> str:
    """Fetch a secret from Streamlit secrets first, then environment variables."""
    if _HAS_STREAMLIT_SECRETS:
        try:
            if key in st.secrets:
                return st.secrets[key]
        except Exception:
            pass
    return os.environ.get(key, default)


# ---- API Keys ----
GROQ_API_KEY = get_secret("GROQ_API_KEY", "")

# ---- Groq Model Settings ----
GROQ_MODEL = "llama-3.3-70b-versatile"
GROQ_TEMPERATURE = 0.2

# ---- Embedding Model (local, free, no API needed) ----
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

# ---- File Upload Settings ----
ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt"]
MAX_FILE_SIZE_MB = 15

# ---- Database ----
DB_PATH = os.path.join(os.path.dirname(__file__), "data", "app.db")

# ---- Risk Levels ----
RISK_LEVELS = ["Low", "Medium", "High", "Critical"]

# ---- App Metadata ----
APP_NAME = "AI-Powered Contract & Legal Document Risk Analyzer"
APP_ICON = "⚖️"