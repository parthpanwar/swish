"""Test doubles. Payloads here are synthetic, shaped like real responses; they are not data."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from swish.ingest.transport import RequestSpec, TransportError, TransportResponse


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


Step = TransportResponse | TransportError | Callable[[RequestSpec], TransportResponse]


class ScriptedTransport:
    """Returns scripted responses in order; the last step repeats."""

    def __init__(self, *steps: Step) -> None:
        self.steps = list(steps)
        self.calls: list[RequestSpec] = []

    def send(self, spec: RequestSpec, timeout: float) -> TransportResponse:
        self.calls.append(spec)
        step = self.steps[min(len(self.calls) - 1, len(self.steps) - 1)]
        if isinstance(step, TransportError):
            raise step
        if isinstance(step, TransportResponse):
            return step
        return step(spec)


def ok(doc: Any, status: int = 200) -> TransportResponse:
    return TransportResponse(status, json.dumps(doc).encode(), "https://example.test/x")


def result_set(name: str, headers: list[str], rows: list[list[Any]]) -> dict[str, Any]:
    return {"resultSets": [{"name": name, "headers": headers, "rowSet": rows}]}
