import logging
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

# Always load .env from the backend/ directory, regardless of cwd
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_ENV_FILE = _BACKEND_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM provider: "groq" or "gemini"
    llm_provider: str = "groq"
    groq_api_key: str = ""
    google_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    gemini_model: str = "gemini-2.0-flash"

    # Embeddings & re-ranking
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # Retrieval
    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k_retrieval: int = 12
    top_k_rerank: int = 5
    multi_query_count: int = 3

    # Storage
    data_dir: Path = Path("data")
    vector_store_dir: Path = Path("data/vector_store")

    # Comma-separated list, e.g. http://localhost:5173,https://your-app.vercel.app
    cors_origins: str = "http://localhost:5173,http://localhost:3000"


def parse_cors_origins(origins: str) -> list:
    return [o.strip() for o in origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if not _ENV_FILE.exists():
        logger.warning(".env not found at %s", _ENV_FILE)
    elif settings.llm_provider == "groq" and not settings.groq_api_key:
        logger.warning("GROQ_API_KEY is empty in %s", _ENV_FILE)
    elif settings.llm_provider == "gemini" and not settings.google_api_key:
        logger.warning("GOOGLE_API_KEY is empty in %s", _ENV_FILE)
    return settings
