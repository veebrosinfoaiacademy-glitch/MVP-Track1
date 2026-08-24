from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Deal Intelligence Platform"
    api_prefix: str = "/api"
    environment: str = "development"
    database_url: str = "sqlite:///./data/app.db"
    frontend_origin: str = "http://localhost:3000"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    storage_provider: str = "local"
    ai_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    ollama_embedding_model: str = "nomic-embed-text"
    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "openai/gpt-oss-120b"
    upload_dir: Path = Path("uploads")
    max_upload_size_mb: int = 25
    allowed_file_extensions: str = "pdf,docx,csv,xlsx"
    chroma_persist_dir: Path = Path("chroma_db")
    chroma_collection_name: str = "deal_documents"
    chunk_size: int = 1000
    chunk_overlap: int = 200
    rag_top_k: int = 5
    risk_analysis_batch_size: int = 5
    risk_max_risks_per_batch: int = 10
    max_financial_upload_size_mb: int = 25
    financial_preview_default_limit: int = 50
    financial_preview_max_limit: int = 200

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()


def allowed_extensions() -> set[str]:
    return {
        extension.strip().lower().lstrip(".")
        for extension in get_settings().allowed_file_extensions.split(",")
        if extension.strip()
    }


def cors_origins() -> list[str]:
    origins = [origin.strip().rstrip("/") for origin in get_settings().cors_origins.split(",") if origin.strip()]
    legacy_origin = get_settings().frontend_origin.strip().rstrip("/")
    if legacy_origin and legacy_origin not in origins:
        origins.append(legacy_origin)
    return origins


def is_production() -> bool:
    return get_settings().environment.lower() == "production"
