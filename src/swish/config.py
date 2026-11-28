"""Environment-based configuration. All settings are read from ``SWISH_*`` variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SWISH_", env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://swish:swish@localhost:5432/swish"
    raw_store: Path = Path("data/raw")
    sources_dir: Path = Path("docs/sources")
    redis_url: str = "redis://localhost:6379/0"
    # AI GM (Phase 6). The key is read from the environment or .env (git-ignored), never code.
    gemini_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("SWISH_GEMINI_API_KEY", "GEMINI_API_KEY")
    )
    gemini_model: str = "gemini-3.8-flash"
    # used in order when the main model stays overloaded (503/429) after retries
    gemini_fallback_models: str = "gemini-3.5-flash-lite,gemini-3.1-flash-lite"

    @field_validator("database_url")
    @classmethod
    def _psycopg_driver(cls, url: str) -> str:
        """Hosted Postgres (Neon, Render) hands out ``postgres://`` or ``postgresql://`` URLs;
        SQLAlchemy needs the psycopg 3 driver named."""
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url.removeprefix(prefix)
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
