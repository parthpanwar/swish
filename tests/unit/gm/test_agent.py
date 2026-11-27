"""Agent loop with a scripted model and a fake tool (no network, no DB)."""

from __future__ import annotations

from typing import Any

import pytest

from swish.gm import agent
from swish.gm.agent import Call, Step
from swish.gm.tools import Tool


class Scripted:
    def __init__(self, steps: list[Step]) -> None:
        self.steps = steps
        self.results: list[Any] = []
        self.users: list[str] = []

    def start(self, system: str, question: str, tools: list[Tool]) -> None:
        assert "SWISH" in system and tools

    def step(self) -> Step:
        return self.steps.pop(0)

    def tool_results(self, results: list[tuple[str, Any]]) -> None:
        self.results.extend(results)

    def user(self, text: str) -> None:
        self.users.append(text)


@pytest.fixture(autouse=True)
def fake_tools(monkeypatch: pytest.MonkeyPatch) -> None:
    def cap_space(session: Any, team: str) -> dict[str, Any]:
        return {"team": team, "cap_space_estimate": 12500000, "kind": "assumed"}

    def boom(session: Any) -> None:
        raise ValueError("db down")

    monkeypatch.setattr(agent, "BY_NAME", {
        "cap": Tool("cap", "", {}, cap_space), "boom": Tool("boom", "", {}, boom)})  # fmt: skip


class _S:
    def rollback(self) -> None:
        pass


def test_grounded_answer_after_tool_call() -> None:
    m = Scripted([Step([Call("cap", {"team": "UTA"})], None),
                  Step([], "UTA has about $12.5M of cap space (assumed).")])  # fmt: skip
    q = "How much cap space does UTA have?"
    a = agent.ask(_S(), q, m, names=set())  # type: ignore[arg-type]
    assert a.grounded and not a.repaired and a.trace[0]["tool"] == "cap"


def test_ungrounded_answer_is_repaired_then_stripped() -> None:
    m = Scripted([Step([Call("cap", {"team": "UTA"})], None),
                  Step([], "UTA has $12.5M. They will win 50 games."),
                  Step([], "UTA has $12.5M. They will win 50 games.")])  # fmt: skip
    a = agent.ask(_S(), "cap space?", m, names=set())  # type: ignore[arg-type]
    assert a.repaired and not a.grounded and a.removed_sentences == 1
    assert "50 games" not in a.answer and "$12.5M" in a.answer
    assert "50" in m.users[0]


def test_tool_errors_go_back_to_the_model() -> None:
    m = Scripted([Step([Call("boom", {}), Call("nope", {})], None),
                  Step([], "I couldn't get that data.")])  # fmt: skip
    a = agent.ask(_S(), "q", m, names=set())  # type: ignore[arg-type]
    assert [r[1]["error"] for r in m.results] == ["db down", "unknown tool 'nope'"]
    assert a.grounded


def test_current_season_from_the_system_prompt_is_grounded() -> None:
    m = Scripted([Step([Call("cap", {"team": "UTA"})], None),
                  Step([], "In 2026-27 (season 2026) UTA has $12.5M of cap space.")])  # fmt: skip
    a = agent.ask(_S(), "cap space?", m, names=set())  # type: ignore[arg-type]
    assert a.grounded and not a.repaired
