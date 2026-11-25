"""Ingestion runs: fetch through the shared fetcher, store raw, and record provenance."""

from __future__ import annotations

import json
import subprocess
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from swish.db.models.raw_meta import IngestionRun, RawPayload
from swish.db.models.ref import Source
from swish.ingest.breaker import CircuitBreaker
from swish.ingest.errors import BlockedError, CircuitOpenError
from swish.ingest.fetcher import Fetcher
from swish.ingest.fingerprint import request_fingerprint, schema_hash
from swish.ingest.policy import SourcePolicy
from swish.ingest.ratelimit import MinIntervalLimiter
from swish.ingest.rawstore import RawRef, RawStore
from swish.ingest.transport import RequestSpec, Transport


@dataclass(frozen=True)
class StoredPayload:
    spec: RequestSpec
    fingerprint: str
    status: int
    url: str | None
    body: bytes
    raw_ref: RawRef | None
    schema_hash: str | None
    fetched_at: datetime

    def json(self) -> Any:
        return json.loads(self.body)


class PayloadCache(Protocol):
    def lookup(self, source_key: str, fingerprint: str) -> Path | None: ...


class SqlPayloadCache:
    """Finds the most recent stored payload for a request fingerprint."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    def lookup(self, source_key: str, fingerprint: str) -> Path | None:
        with self.sessions.begin() as s:
            path = s.scalar(
                select(RawPayload.storage_path)
                .join(Source, Source.source_id == RawPayload.source_id)
                .where(
                    Source.source_key == source_key,
                    RawPayload.request_fingerprint == fingerprint,
                    RawPayload.storage_path.is_not(None),
                    RawPayload.http_status == 200,
                )
                .order_by(RawPayload.fetched_at.desc())
                .limit(1)
            )
        return Path(path) if path else None


class RunRecorder(Protocol):
    def start_run(
        self, source_key: str, job: str, partition_key: str | None, params: dict[str, Any]
    ) -> int: ...
    def record_payload(self, run_id: int, source_key: str, payload: StoredPayload) -> None: ...
    def finish_run(
        self, run_id: int, status: str, n_requests: int, n_rows: int, error: str | None
    ) -> None: ...


@dataclass
class InMemoryRunRecorder:
    """For tests and ``--dry-run``: keeps run records in memory instead of Postgres."""

    runs: dict[int, dict[str, Any]] = field(default_factory=dict)
    payloads: list[tuple[int, StoredPayload]] = field(default_factory=list)

    def start_run(
        self, source_key: str, job: str, partition_key: str | None, params: dict[str, Any]
    ) -> int:
        run_id = len(self.runs) + 1
        self.runs[run_id] = {"source": source_key, "job": job, "status": "running"}
        return run_id

    def record_payload(self, run_id: int, source_key: str, payload: StoredPayload) -> None:
        self.payloads.append((run_id, payload))

    def finish_run(
        self, run_id: int, status: str, n_requests: int, n_rows: int, error: str | None
    ) -> None:
        self.runs[run_id].update(status=status, n_requests=n_requests, n_rows=n_rows, error=error)


class SqlRunRecorder:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions
        self._source_ids: dict[str, int] = {}

    def _source_id(self, session: Session, key: str) -> int:
        if key not in self._source_ids:
            sid = session.scalar(select(Source.source_id).where(Source.source_key == key))
            if sid is None:
                raise LookupError(f"source '{key}' is not registered in ref.sources")
            self._source_ids[key] = sid
        return self._source_ids[key]

    def start_run(
        self, source_key: str, job: str, partition_key: str | None, params: dict[str, Any]
    ) -> int:
        with self.sessions.begin() as s:
            run = IngestionRun(
                source_id=self._source_id(s, source_key),
                job=job,
                partition_key=partition_key,
                status="running",
                params=params,
                code_version=code_version(),
            )
            s.add(run)
            s.flush()
            return run.run_id

    def record_payload(self, run_id: int, source_key: str, payload: StoredPayload) -> None:
        with self.sessions.begin() as s:
            s.add(
                RawPayload(
                    run_id=run_id,
                    source_id=self._source_id(s, source_key),
                    endpoint=payload.spec.endpoint,
                    request_fingerprint=payload.fingerprint,
                    params=payload.spec.params,
                    url=payload.url,
                    http_status=payload.status,
                    sha256=payload.raw_ref.sha256 if payload.raw_ref else "",
                    storage_path=str(payload.raw_ref.path) if payload.raw_ref else None,
                    byte_size=len(payload.body),
                    schema_hash=payload.schema_hash,
                    fetched_at=payload.fetched_at,
                )
            )

    def finish_run(
        self, run_id: int, status: str, n_requests: int, n_rows: int, error: str | None
    ) -> None:
        with self.sessions.begin() as s:
            run = s.get_one(IngestionRun, run_id)
            run.status, run.n_requests, run.n_rows, run.error = status, n_requests, n_rows, error
            run.finished_at = datetime.now(UTC)


def code_version() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


class RunHandle:
    def __init__(self, ctx: IngestionContext, run_id: int) -> None:
        self.ctx = ctx
        self.run_id = run_id
        self.n_rows = 0

    def fetch(self, spec: RequestSpec) -> StoredPayload:
        payload = self.ctx.fetch(spec)
        self.ctx.recorder.record_payload(self.run_id, self.ctx.policy.source_key, payload)
        return payload

    def add_rows(self, n: int) -> None:
        self.n_rows += n


class IngestionContext:
    def __init__(
        self,
        policy: SourcePolicy,
        fetcher: Fetcher,
        store: RawStore,
        recorder: RunRecorder,
        cache: PayloadCache | None = None,
    ) -> None:
        policy.require_approved()
        self.policy = policy
        self.fetcher = fetcher
        self.store = store
        self.recorder = recorder
        self.cache = cache
        self.cache_hits = 0

    @classmethod
    def build(
        cls,
        policy: SourcePolicy,
        transport: Transport,
        store: RawStore,
        recorder: RunRecorder,
        *,
        cache: PayloadCache | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> IngestionContext:
        limiter = MinIntervalLimiter(
            policy.min_interval_seconds, policy.jitter_seconds, clock=clock, sleep=sleep
        )
        fetcher = Fetcher(
            transport,
            limiter,
            CircuitBreaker(clock=clock),
            timeout=policy.timeout_seconds,
            sleep=sleep,
        )
        return cls(policy, fetcher, store, recorder, cache)

    def fetch(self, spec: RequestSpec) -> StoredPayload:
        key = self.policy.source_key
        fingerprint = request_fingerprint(key, spec.endpoint, spec.params)
        if spec.reuse_cache and self.cache is not None:
            path = self.cache.lookup(key, fingerprint)
            if path is not None and path.exists():
                body = self.store.get(path)
                self.cache_hits += 1
                return StoredPayload(
                    spec=spec,
                    fingerprint=fingerprint,
                    status=200,
                    url=f"cache://{path.name}",
                    body=body,
                    raw_ref=RawRef(path.name.removesuffix(".json.gz"), path, len(body)),
                    schema_hash=schema_hash(json.loads(body)),
                    fetched_at=datetime.now(UTC),
                )
        resp = self.fetcher.fetch(spec)
        raw_ref = (
            self.store.put(key, spec.endpoint, spec.partition, resp.body)
            if self.policy.allowed_to_cache_raw
            else None
        )
        shash = schema_hash(json.loads(resp.body)) if spec.expects_json else None
        return StoredPayload(
            spec=spec,
            fingerprint=fingerprint,
            status=resp.status,
            url=resp.url,
            body=resp.body,
            raw_ref=raw_ref,
            schema_hash=shash,
            fetched_at=datetime.now(UTC),
        )

    @contextmanager
    def run(
        self, job: str, partition_key: str | None = None, params: dict[str, Any] | None = None
    ) -> Iterator[RunHandle]:
        run_id = self.recorder.start_run(self.policy.source_key, job, partition_key, params or {})
        handle = RunHandle(self, run_id)
        start_requests = self.fetcher.requests_sent
        status, error = "success", None
        try:
            yield handle
        except BlockedError as exc:
            status, error = "blocked", str(exc)
            raise
        except CircuitOpenError as exc:
            status, error = "degraded", str(exc)
            raise
        except BaseException as exc:
            status, error = "failed", f"{type(exc).__name__}: {exc}"
            raise
        finally:
            self.recorder.finish_run(
                run_id, status, self.fetcher.requests_sent - start_requests, handle.n_rows, error
            )
