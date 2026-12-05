import os

from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "google")
LLM_MODEL = os.environ.get("LLM_MODEL", "gemini-3.5-flash-lite")
QDRANT_LOCAL_PATH = os.environ.get("QDRANT_LOCAL_PATH", "qdrant_data")
QDRANT_COLLECTION = os.environ.get("QDRANT_COLLECTION", "venezia_parts")
TOP_K = int(os.environ.get("TOP_K", "5"))
LLM_TIMEOUT_SECONDS = int(os.environ.get("LLM_TIMEOUT_SECONDS", "30"))
LLM_MAX_RETRIES = int(os.environ.get("LLM_MAX_RETRIES", "2"))
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
