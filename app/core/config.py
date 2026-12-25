from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",

    )

    # Gemini chat configuration
    chat_model: str = "gemini-3.8-flash"
    chat_max_output_tokens: int = Field(
        default=500,
        gt=0,
        le=1000,
    )

    # Application settings
    app_name: str = "Palm Mind RAG Backend"
    app_env: Literal["local", "development", "test", "production"] = "local"
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # Gemini configuration
    gemini_api_key: SecretStr | None = None
    embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = Field(default=3072, gt=0)

    # Pinecone configuration
    pinecone_api_key: SecretStr | None = None
    pinecone_index_name: str = "palmmind-knowledge"
    pinecone_namespace: str = "default"

    # Database configuration
    database_url: SecretStr
    redis_url: SecretStr

    # File upload configuration
    max_upload_size_mb: int = Field(default=20, gt=0, le=100)

    @property
    def max_upload_size_bytes(self) -> int:
        """Return the maximum upload size in bytes."""
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings instance."""
    return Settings()  # type: ignore[call-arg]