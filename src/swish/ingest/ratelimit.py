"""Minimum-interval rate limiting with jitter.

Sources like NBA Stats are polite-use APIs, so the policy is "at most one request every N seconds",
not a burst budget. The limiter is in-process; a Redis-backed limiter shared across workers is
added in Phase 2 when Dagster runs jobs in parallel.
"""

from __future__ import annotations

import random
import threading
import time
from collections.abc import Callable


class MinIntervalLimiter:
    def __init__(
        self,
        min_interval: float,
        jitter: float = 0.0,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        rng: random.Random | None = None,
    ) -> None:
        if min_interval < 0 or jitter < 0:
            raise ValueError("min_interval and jitter must be non-negative")
        self.min_interval = min_interval
        self.jitter = jitter
        self._clock = clock
        self._sleep = sleep
        self._rng = rng or random.Random()
        self._next_allowed: float | None = None
        self._lock = threading.Lock()

    def acquire(self) -> float:
        """Block until a request may be sent. Returns the seconds waited."""
        with self._lock:
            now = self._clock()
            waited = 0.0
            if self._next_allowed is not None and now < self._next_allowed:
                waited = self._next_allowed - now
                self._sleep(waited)
                now = self._next_allowed
            spacing = self.min_interval + self._rng.uniform(-self.jitter, self.jitter)
            self._next_allowed = now + max(spacing, 0.0)
            return waited
