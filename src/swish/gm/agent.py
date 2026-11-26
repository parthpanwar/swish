"""AI GM agent loop (docs/05 §5.12).

The model answers only through SWISH tools. When it gives a final answer:
1. **Grounding check** (``grounding.check``) of every number and player name.
2. **One repair round:** if anything isn't grounded, the model is told exactly which tokens
   failed and asked to rewrite.
3. **Fallback:** if it still fails, sentences with ungrounded tokens are removed and the answer
   says so.

The model sits behind ``ModelClient``, so tests use a scripted fake. ``GeminiClient`` is the
production adapter (Google AI Studio key, ``SWISH_GEMINI_API_KEY`` or ``GEMINI_API_KEY``).
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.gm.grounding import Report, check
from swish.gm.tools import BY_NAME, TOOLS, Tool

SYSTEM = """You are the SWISH AI General Manager, an NBA front-office analyst.
Rules:
- Get every fact from the tools. Never state a number, season or player name that isn't in a
  tool result from this conversation (or in the question). Copy numbers as the tools give them;
  you may round (e.g. 30300000 -> $30.3M, 0.28 -> 28%).
- Say what kind each number is: observed, assumed (salary estimates), predicted (model
  outputs) or simulated. Simulations and projections are uncertain: give the interval when a
  tool returns one.
- The current season is 2026-27 (season id 2026). For trades, look up player_ids with
  search_players first. Picks are written 'ORIG-YEAR-ROUND', e.g. 'BOS-2027-1'.
- Keep legality ("is it allowed under the CBA") separate from value ("is it good").
- Answer format (markdown): **Recommendation** (1-3 sentences), **Evidence** (bullets with the
  numbers), **Confidence** (what the intervals say), **Limitations**.
- If the tools can't answer, say so plainly instead of guessing."""


@dataclass
class Call:
    name: str
    args: dict[str, Any]


@dataclass
class Step:
    calls: list[Call]
    text: str | None


class ModelClient(Protocol):
    def start(self, system: str, question: str, tools: list[Tool]) -> None: ...
    def step(self) -> Step: ...
    def tool_results(self, results: list[tuple[str, Any]]) -> None: ...
    def user(self, text: str) -> None: ...


@dataclass
class Answer:
    question: str
    answer: str
    grounded: bool
    repaired: bool
    removed_sentences: int
    report: Report
    trace: list[dict[str, Any]] = field(default_factory=list)
    model: str = ""
    seconds: float = 0.0


def player_names(session: Session) -> set[str]:
    return {str(r[0]) for r in session.execute(text("SELECT full_name FROM ref.players"))}


def _strip(answer: str, rep: Report) -> tuple[str, int]:
    bad = rep.ungrounded_numbers + rep.ungrounded_names
    parts = re.split(r"(?<=[.!?])\s+|\n", answer)
    keep = [p for p in parts if not any(b and b in p for b in bad)]
    return "\n".join(keep), len(parts) - len(keep)


def ask(
    session: Session,
    question: str,
    client: ModelClient,
    names: set[str] | None = None,
    max_steps: int = 10,
    model_name: str = "",
) -> Answer:
    t0 = time.time()
    names = names if names is not None else player_names(session)
    client.start(SYSTEM, question, TOOLS)
    results: list[Any] = []
    trace: list[dict[str, Any]] = []
    repaired = False
    answer = ""
    rep = Report(False, 0)
    for _ in range(max_steps):
        st = client.step()
        if st.calls:
            out: list[tuple[str, Any]] = []
            for c in st.calls:
                tool = BY_NAME.get(c.name)
                try:
                    if tool is None:
                        raise ValueError(f"unknown tool {c.name!r}")
                    r: Any = tool.fn(session, **c.args)
                except Exception as exc:  # a tool error goes back to the model, not the user
                    session.rollback()
                    r = {"error": str(getattr(exc, "detail", exc))[:300]}
                r = json.loads(json.dumps(r, default=str))
                results.append(r)
                out.append((c.name, r))
                trace.append({"tool": c.name, "args": c.args,
                              "result_preview": json.dumps(r)[:400]})  # fmt: skip
            client.tool_results(out)
            continue
        answer = st.text or ""
        rep = check(answer, results, question, names)
        if rep.ok or repaired:
            break
        repaired = True
        client.user(
            "Grounding check failed. These tokens are not in any tool result: "
            f"numbers {rep.ungrounded_numbers}, player names {rep.ungrounded_names}. "
            "Rewrite the answer using only values and names from the tool results "
            "(call more tools if needed)."
        )
    removed = 0
    if not rep.ok and answer:
        answer, removed = _strip(answer, rep)
        answer += (
            "\n\n_Some statements were removed because their numbers or names weren't backed "
            "by a SWISH tool result._"
        )
    if not answer:
        answer = "I couldn't complete this with the available tools."
    return Answer(question, answer, rep.ok, repaired, removed, rep, trace, model_name,
                  round(time.time() - t0, 1))  # fmt: skip


class GeminiClient:
    """Google Gemini (AI Studio) adapter, using the google-genai SDK with manual function
    calling."""

    def __init__(self, api_key: str, model: str) -> None:
        from google import genai

        self.genai = genai
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.contents: list[Any] = []
        self.config: Any = None

    def start(self, system: str, question: str, tools: list[Tool]) -> None:
        from google.genai import types

        decls = [
            types.FunctionDeclaration(
                name=t.name, description=t.description,
                parameters_json_schema=t.parameters,
            )
            for t in tools
        ]  # fmt: skip
        self.config = types.GenerateContentConfig(
            system_instruction=system,
            tools=[types.Tool(function_declarations=decls)],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.2,
        )
        self.contents = [types.Content(role="user", parts=[types.Part.from_text(text=question)])]

    def step(self) -> Step:
        resp = self.client.models.generate_content(
            model=self.model, contents=self.contents, config=self.config
        )
        if resp.candidates and resp.candidates[0].content:
            self.contents.append(resp.candidates[0].content)
        calls = [Call(str(fc.name), dict(fc.args or {})) for fc in (resp.function_calls or [])]
        return Step(calls, None if calls else (resp.text or ""))

    def tool_results(self, results: list[tuple[str, Any]]) -> None:
        from google.genai import types

        parts = [types.Part.from_function_response(name=n, response={"result": r})
                 for n, r in results]  # fmt: skip
        self.contents.append(types.Content(role="tool", parts=parts))

    def user(self, text_: str) -> None:
        from google.genai import types

        self.contents.append(types.Content(role="user", parts=[types.Part.from_text(text=text_)]))


def gemini_from_settings() -> tuple[GeminiClient, str]:
    from swish.config import get_settings

    s = get_settings()
    if s.gemini_api_key is None:
        raise RuntimeError(
            "No Gemini key: set SWISH_GEMINI_API_KEY (or GEMINI_API_KEY) in the environment or .env"
        )
    return GeminiClient(s.gemini_api_key.get_secret_value(), s.gemini_model), s.gemini_model
