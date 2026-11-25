"""Provenance columns shared by every fact table (see docs/03-database-schema.md §3.1)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, SmallInteger, Text, func
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

QUALITY_FLAGS = ("ok", "imputed", "conflicting", "suspect")


class ProvenanceMixin:
    @declared_attr
    def source_id(cls) -> Mapped[int]:
        return mapped_column(SmallInteger, ForeignKey("ref.sources.source_id"), nullable=False)

    @declared_attr
    def ingestion_run_id(cls) -> Mapped[int | None]:
        return mapped_column(BigInteger, ForeignKey("raw_meta.ingestion_runs.run_id"))

    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    quality_flag: Mapped[str] = mapped_column(Text, nullable=False, server_default="ok")


def quality_check() -> CheckConstraint:
    """A fresh CHECK constraint for ``quality_flag``; add one to each provenance table."""
    flags = ", ".join(f"'{f}'" for f in QUALITY_FLAGS)
    return CheckConstraint(f"quality_flag IN ({flags})", name="quality_flag")
