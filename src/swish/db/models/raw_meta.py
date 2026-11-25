"""Ingestion bookkeeping: runs, raw payload index, watermarks, data-quality results."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from swish.db.models.base import Base


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"
    __table_args__ = {"schema": "raw_meta"}

    run_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    source_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("ref.sources.source_id"))
    job: Mapped[str] = mapped_column(Text)
    partition_key: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)  # running|success|failed|blocked|degraded
    params: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")
    code_version: Mapped[str | None] = mapped_column(Text)
    n_requests: Mapped[int] = mapped_column(Integer, server_default="0")
    n_rows: Mapped[int] = mapped_column(Integer, server_default="0")
    error: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RawPayload(Base):
    __tablename__ = "raw_payloads"
    __table_args__ = (
        Index("ix_raw_payloads_fingerprint", "request_fingerprint"),
        {"schema": "raw_meta"},
    )

    payload_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("raw_meta.ingestion_runs.run_id"))
    source_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("ref.sources.source_id"))
    endpoint: Mapped[str] = mapped_column(Text)
    request_fingerprint: Mapped[str] = mapped_column(Text)
    params: Mapped[dict[str, Any]] = mapped_column(JSONB)
    url: Mapped[str | None] = mapped_column(Text)
    http_status: Mapped[int | None] = mapped_column(SmallInteger)
    sha256: Mapped[str] = mapped_column(Text)
    storage_path: Mapped[str | None] = mapped_column(Text)  # NULL when caching is not permitted
    byte_size: Mapped[int] = mapped_column(Integer)
    schema_hash: Mapped[str | None] = mapped_column(Text)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Watermark(Base):
    __tablename__ = "watermarks"
    __table_args__ = {"schema": "raw_meta"}

    source_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.sources.source_id"), primary_key=True
    )
    endpoint: Mapped[str] = mapped_column(Text, primary_key=True)
    partition_key: Mapped[str] = mapped_column(Text, primary_key=True)
    last_success_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_event_date: Mapped[date | None] = mapped_column(Date)
    finalized: Mapped[bool] = mapped_column(Boolean, server_default="false")


class DataQualityResult(Base):
    __tablename__ = "data_quality_results"
    __table_args__ = {"schema": "raw_meta"}

    result_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    run_id: Mapped[int | None] = mapped_column(ForeignKey("raw_meta.ingestion_runs.run_id"))
    check_name: Mapped[str] = mapped_column(Text)
    table_name: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(Text)  # block|flag|revision
    passed: Mapped[bool] = mapped_column(Boolean)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
