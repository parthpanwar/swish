import pytest

from swish.ingest.breaker import CircuitBreaker
from swish.ingest.errors import BlockedError, CircuitOpenError, FetchError, RetryableError
from swish.ingest.fetcher import Fetcher
from swish.ingest.ratelimit import MinIntervalLimiter
from swish.ingest.transport import RequestSpec, TransportError, TransportResponse
from tests.fakes import FakeClock, ScriptedTransport, ok

SPEC = RequestSpec("leaguedashplayerstats", {"Season": "2025-26"})


def make(transport: ScriptedTransport, threshold: int = 10) -> tuple[Fetcher, FakeClock]:
    clock = FakeClock()
    fetcher = Fetcher(
        transport,
        MinIntervalLimiter(2.5, clock=clock, sleep=clock.sleep),
        CircuitBreaker(threshold=threshold, clock=clock),
        sleep=clock.sleep,
    )
    return fetcher, clock


def test_retries_transient_errors_then_succeeds() -> None:
    t = ScriptedTransport(
        TransportResponse(503, b"", None),
        TransportError("timeout", retryable=True),
        ok({"resultSets": []}),
    )
    fetcher, _ = make(t)
    assert fetcher.fetch(SPEC).status == 200
    assert len(t.calls) == 3
    assert fetcher.breaker.consecutive_failures == 0


def test_gives_up_after_max_attempts() -> None:
    t = ScriptedTransport(TransportResponse(429, b"", None))
    fetcher, _ = make(t)
    with pytest.raises(RetryableError):
        fetcher.fetch(SPEC)
    assert len(t.calls) == 5


@pytest.mark.parametrize("status", [401, 403])
def test_block_status_stops_without_retry(status: int) -> None:
    t = ScriptedTransport(TransportResponse(status, b"denied", None))
    fetcher, _ = make(t)
    with pytest.raises(BlockedError):
        fetcher.fetch(SPEC)
    assert len(t.calls) == 1


def test_html_where_json_expected_is_treated_as_block() -> None:
    t = ScriptedTransport(TransportResponse(200, b"<html>challenge</html>", None))
    fetcher, _ = make(t)
    with pytest.raises(BlockedError, match="expected JSON"):
        fetcher.fetch(SPEC)
    assert len(t.calls) == 1


def test_client_error_is_not_retried() -> None:
    t = ScriptedTransport(TransportResponse(404, b"", None))
    fetcher, _ = make(t)
    with pytest.raises(FetchError):
        fetcher.fetch(SPEC)
    assert len(t.calls) == 1


def test_circuit_opens_and_stops_further_requests() -> None:
    t = ScriptedTransport(TransportError("timeout", retryable=True))
    fetcher, _ = make(t, threshold=3)
    with pytest.raises(CircuitOpenError):
        fetcher.fetch(SPEC)
    assert len(t.calls) == 3
    with pytest.raises(CircuitOpenError):
        fetcher.fetch(SPEC)
    assert len(t.calls) == 3  # no request sent while open


def test_requests_are_rate_limited() -> None:
    t = ScriptedTransport(ok({}))
    fetcher, clock = make(t)
    for _ in range(4):
        fetcher.fetch(SPEC)
    assert clock.sleeps == pytest.approx([2.5, 2.5, 2.5])
