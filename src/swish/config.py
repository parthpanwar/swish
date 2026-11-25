"""Environment-based configuration. All settings are read from ``SWISH_*`` variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SWISH_", env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://swish:swish@localhost:5432/swish"
    raw_store: Path = Path("data/raw")
    sources_dir: Path = Path("docs/sources")
    redis_url: str = "redis://localhost:6379/0"


@lru_cache
def get_settings() -> Settings:
    return Settings()
