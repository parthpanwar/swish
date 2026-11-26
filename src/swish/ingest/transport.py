"""Transports send one request and return the raw response. They never retry or sleep;
that is the fetcher's job, so every source gets the same retry, limit and block handling."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx


@dataclass(frozen=True)
class RequestSpec:
    endpoint: str
    params: dict[str, Any] = field(default_factory=dict)
    partition: str = "all"
    expects_json: bool = True
    # Serve from the raw store if this exact request was fetched before. Only for data that
    # can no longer change (finalised seasons).
    reuse_cache: bool = False
    # Per-request timeout override (seconds) for unusually large responses.
    timeout: float | None = None


@dataclass(frozen=True)
class TransportResponse:
    status: int
    body: bytes
    url: str | None = None


class TransportError(Exception):
    def __init__(self, message: str, *, retryable: bool) -> None:
        super().__init__(message)
        self.retryable = retryable


class Transport(Protocol):
    def send(self, spec: RequestSpec, timeout: float) -> TransportResponse: ...


class HttpxTransport:
    """Plain HTTP GET against ``base_url/<endpoint>``. Used for open sources (e.g. GitHub
    release assets). It identifies itself honestly; it does not imitate a browser."""

    def __init__(self, base_url: str, client: httpx.Client | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.client = client or httpx.Client(
            headers={"User-Agent": "swish-research-ingest/0.1"}, follow_redirects=True
        )

    def send(self, spec: RequestSpec, timeout: float) -> TransportResponse:
        url = f"{self.base_url}/{spec.endpoint.lstrip('/')}"
        try:
            resp = self.client.get(url, params=spec.params, timeout=timeout)
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            raise TransportError(f"{type(exc).__name__}: {exc}", retryable=True) from exc
        except httpx.HTTPError as exc:
            raise TransportError(f"{type(exc).__name__}: {exc}", retryable=False) from exc
        return TransportResponse(resp.status_code, resp.content, str(resp.url))
