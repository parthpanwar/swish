import random

import pytest

from swish.ingest.breaker import CircuitBreaker
from swish.ingest.errors import CircuitOpenError
from swish.ingest.ratelimit import MinIntervalLimiter
from tests.fakes import FakeClock


def test_first_request_is_immediate_then_spaced() -> None:
    clock = FakeClock()
    lim = MinIntervalLimiter(2.5, clock=clock, sleep=clock.sleep)
    assert lim.acquire() == 0
    assert lim.acquire() == pytest.approx(2.5)
    assert lim.acquire() == pytest.approx(2.5)
    assert clock.now == pytest.approx(5.0)


def test_no_wait_when_enough_time_passed() -> None:
    clock = FakeClock()
    lim = MinIntervalLimiter(2.0, clock=clock, sleep=clock.sleep)
    lim.acquire()
    clock.now += 10
    assert lim.acquire() == 0


def test_jitter_stays_within_bounds() -> None:
    clock = FakeClock()
    lim = MinIntervalLimiter(2.0, 0.5, clock=clock, sleep=clock.sleep, rng=random.Random(7))
    lim.acquire()
    waits = [lim.acquire() for _ in range(200)]
    assert all(1.5 <= w <= 2.5 for w in waits)
    assert max(waits) - min(waits) > 0.5  # jitter is actually applied


def test_negative_interval_rejected() -> None:
    with pytest.raises(ValueError):
        MinIntervalLimiter(-1)


def test_breaker_opens_after_threshold_and_half_opens_after_cooldown() -> None:
    clock = FakeClock()
    br = CircuitBreaker(threshold=3, cooldown=60, clock=clock)
    for _ in range(2):
        br.record_failure()
    br.check()  # still closed
    br.record_failure()
    with pytest.raises(CircuitOpenError):
        br.check()
    clock.now += 61
    br.check()  # half-open: one trial allowed
    br.record_failure()  # trial fails -> open again immediately
    with pytest.raises(CircuitOpenError):
        br.check()


def test_breaker_success_resets() -> None:
    br = CircuitBreaker(threshold=2, clock=FakeClock())
    br.record_failure()
    br.record_success()
    br.record_failure()
    br.check()
