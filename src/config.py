from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API
    OPENAI_API_KEY: str | None = None

    # Database
    DATABASE_URL: str = "postgresql://user:pass@localhost:5432/aira_db"

    # LLM
    MODEL_NAME: str = "gpt-4o-mini"
    OPENAI_MODEL_NAME: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    TEMPERATURE: float = 0.15
    MAX_HISTORY_LENGTH: int = 5

    # Feature toggles
    ENABLE_WEB_SEARCH: bool = True
    ENABLE_VECTOR_SEARCH: bool = True

    # Optional external providers
    TAVILY_API_KEY: str | None = None
    
    SERPER_API_KEY: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()