"""Validated settings (fail-fast in production, dev-friendly defaults)."""

from __future__ import annotations

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ENVIRONMENT: str = "development"
    HOST: str = "127.0.0.1"  # safe local default; container CMD binds 0.0.0.0 explicitly
    PORT: int = 8000
    LOG_LEVEL: str = "info"
    DATA_DIR: str = "./data"

    # Auth: empty API_KEY = open dev mode (warning logged at startup).
    # Production refuses to start without >= 32 chars (generate: openssl rand -hex 32).
    API_KEY: str = ""
    # Comma-separated CORS origins for the API (the Streamlit UI is same-origin
    # proxied in Compose; browsers calling the API directly need an entry here).
    ALLOWED_ORIGINS: str = "http://localhost:8501,http://localhost:3000"

    RATE_LIMIT_ENABLED: bool = True
    GLOBAL_LIMIT_PER_MINUTE: int = 120
    QUERY_LIMIT_PER_MINUTE: int = 30
    INGEST_LIMIT_PER_MINUTE: int = 20

    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 100
    MAX_TEXT_CHARS: int = 200_000
    MAX_UPLOAD_BYTES: int = 1_000_000

    # Optional LLM generation. Unset = offline extractive answers (default).
    # Provider resolution (get_provider in generation.py):
    #   LLM_PROVIDER=openrouter|openai|extractive  (explicit, wins)
    #   else OPENROUTER_API_KEY set -> openrouter (free-tier friendly)
    #   else LLM_API_KEY set       -> openai-compatible at LLM_BASE_URL
    #   else                       -> extractive (offline)
    LLM_PROVIDER: str = ""  # auto
    LLM_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    # Empty = derived from provider (openrouter.ai / api.openai.com).
    LLM_BASE_URL: str = ""
    # Empty = provider default (openrouter/free | gpt-4o-mini). ANY model id
    # the provider supports works here, incl. OpenRouter `:free` variants.
    LLM_MODEL: str = ""
    LLM_APP_TITLE: str = "RagSystem"

    PERSIST_INDEX: bool = True
    # Ingest DATA_DIR/sample_docs/*.md on startup when the index is empty.
    SEED_SAMPLE_DOCS: bool = False

    @model_validator(mode="after")
    def _prod_requires_key(self):
        if self.ENVIRONMENT == "production" and len(self.API_KEY) < 32:
            raise ValueError("API_KEY must be set (>=32 chars) when ENVIRONMENT=production")
        if self.CHUNK_SIZE <= self.CHUNK_OVERLAP or self.CHUNK_OVERLAP < 0:
            raise ValueError("CHUNK_SIZE must be > CHUNK_OVERLAP >= 0")
        return self

    def allowed_origins(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


settings = Settings()
