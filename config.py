"""
Load configuration from environment variables.
Copy .env.example to .env and adjust values.
"""

import os

from dotenv import load_dotenv

load_dotenv()

# ChromaDB: use HTTP client (Docker) or local persistent client
CHROMA_USE_HTTP = os.getenv("CHROMA_USE_HTTP", "true").lower() in ("1", "true", "yes")
CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
CHROMA_DATA_PATH = os.getenv("CHROMA_DATA_PATH", "./my_local_data")
CHROMA_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "articles")

# Ollama
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "localhost")
OLLAMA_PORT = int(os.getenv("OLLAMA_PORT", "11435"))
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL") or f"http://{OLLAMA_HOST}:{OLLAMA_PORT}"
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "tinyllama")
OLLAMA_ANSWER_ENABLED = os.getenv("OLLAMA_ANSWER_ENABLED", "false").lower() in ("1", "true", "yes")

# FastAPI
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8001"))

# Ask-local
ASK_LOCAL_N_RESULTS = int(os.getenv("ASK_LOCAL_N_RESULTS", "3"))

# Reranking with cross-encoder (applied to search results when enabled)
RERANK_ENABLED = os.getenv("RERANK_ENABLED", "false").lower() in ("1", "true", "yes")
RERANK_MODEL = os.getenv("RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
RERANK_TOP_K = int(os.getenv("RERANK_TOP_K", "10"))  # max number of results after rerank (0 = keep all)
