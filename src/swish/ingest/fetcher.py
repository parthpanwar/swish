"""The one place where requests are rate-limited, retried, classified and circuit-broken."""

from __future__ import annotations

import json
import time
from collections.abc import Callable

from tenacity import (
    Retrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)

from swish.ingest.breaker import CircuitBreaker
from swish.ingest.errors import BlockedError, FetchError, RetryableError
from swish.ingest.ratelimit import MinIntervalLimiter
from swish.ingest.transport import RequestSpec, Transport, TransportError, TransportResponse

RETRYABLE_STATUS = frozenset({408, 429, 500, 502, 503, 504})
BLOCK_STATUS = frozenset({401, 403})


def classify(resp: TransportResponse, spec: RequestSpec) -> None:
    """Raise the right error for a bad response; return silently for a good one."""
    if resp.status in BLOCK_STATUS:
        raise BlockedError(f"HTTP {resp.status} from {resp.url}")
    if resp.status in RETRYABLE_STATUS:
        raise RetryableError(f"HTTP {resp.status} from {resp.url}")
    if not 200 <= resp.status < 300:
        raise FetchError(f"HTTP {resp.status} from {resp.url}")
    if spec.expects_json:
        try:
            json.loads(resp.body)
        except ValueError as exc:
            snippet = resp.body[:120].decode("utf-8", "replace")
            raise BlockedError(
                f"expected JSON but got {snippet!r} from {resp.url}; possible bot challenge"
            ) from exc


class Fetcher:
    def __init__(
        self,
        transport: Transport,
        limiter: MinIntervalLimiter,
        breaker: CircuitBreaker,
        *,
        timeout: float = 30.0,
        max_attempts: int = 5,
        backoff_base: float = 4.0,
        backoff_max: float = 120.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.transport = transport
        self.limiter = limiter
        self.breaker = breaker
        self.timeout = timeout
        self.max_attempts = max_attempts
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max
        self._sleep = sleep
        self.requests_sent = 0

    def _attempt(self, spec: RequestSpec) -> TransportResponse:
        self.breaker.check()
        self.limiter.acquire()
        self.requests_sent += 1
        try:
            resp = self.transport.send(spec, spec.timeout or self.timeout)
        except TransportError as exc:
            self.breaker.record_failure()
            if exc.retryable:
                raise RetryableError(str(exc)) from exc
            raise FetchError(str(exc)) from exc
        try:
            classify(resp, spec)
        except (RetryableError, BlockedError):
            self.breaker.record_failure()
            raise
        self.breaker.record_success()
        return resp

    def fetch(self, spec: RequestSpec) -> TransportResponse:
        retrying = Retrying(
            stop=stop_after_attempt(self.max_attempts),
            wait=wait_random_exponential(multiplier=self.backoff_base, max=self.backoff_max),
            retry=retry_if_exception_type(RetryableError),
            sleep=self._sleep,
            reraise=True,
        )
        return retrying(self._attempt, spec)
