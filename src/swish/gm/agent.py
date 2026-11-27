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
from typing import Any, ClassVar, Protocol

from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.gm.grounding import Report, check
from swish.gm.tools import BY_NAME, TOOLS, Tool, humanize

# facts stated in the system prompt count as grounded (the season the GM is told about)
EVIDENCE_ROWS = 10


def _evidence(r: Any, depth: int = 0) -> Any:
    """A trimmed copy of a tool result for the evidence panel: long lists keep their first
    rows (with a count of the rest), and deep nesting collapses to a short summary."""
    if isinstance(r, list):
        if depth >= 2:
            return f"{len(r)} items"
        kept = [_evidence(x, depth + 1) for x in r[:EVIDENCE_ROWS]]
        if len(r) > EVIDENCE_ROWS:
            kept.append(f"... and {len(r) - EVIDENCE_ROWS} more")
        return kept
    if isinstance(r, dict):
        if depth >= 3:
            return f"{len(r)} fields"
        return {k: _evidence(v, depth + 1) for k, v in r.items()}
    return r


SYSTEM_FACTS = "current season 2026-27 (2026-2027, season id 2026)"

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
- When the question asks for a number (odds, wins, salary, pick), state that exact number from
  the tool result in the first sentence.
- Player facts (draft year and pick number, team, recent seasons) come from player_profile:
  call search_players to get the player_id, then player_profile. Don't say the data is missing
  before trying.
- Write seasons as "2026-27", not as bare years.
- Name players and teams in words (Luka Dončić, the Dallas Mavericks). Never show player_ids,
  tool names or field names (wins_mean, p_playoffs, post_salary): write "projected wins",
  "playoff odds", "payroll after the trade".
- Write for a front-office reader: money as $X.XM (e.g. 51764408 -> $51.8M), shares as
  percentages (0.283 -> 28.3%), and never raw field names like cap_space_estimate.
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
                r = humanize(json.loads(json.dumps(r, default=str)))
                results.append(r)
                out.append((c.name, r))
                preview = json.dumps(r, ensure_ascii=False)[:400]
                trace.append(
                    {
                        "tool": c.name,
                        "args": c.args,
                        "result_preview": preview,
                        "result": _evidence(r),
                    }
                )
            client.tool_results(out)
            continue
        answer = st.text or ""
        rep = check(answer, results, f"{question} {SYSTEM_FACTS}", names)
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
    used = str(getattr(client, "model", "") or model_name)  # the model that actually answered
    return Answer(question, answer, rep.ok, repaired, removed, rep, trace, used,
                  round(time.time() - t0, 1))  # fmt: skip


class GeminiClient:
    """Google Gemini (AI Studio) adapter, using the google-genai SDK with manual function
    calling."""

    def __init__(self, api_key: str, model: str, fallbacks: tuple[str, ...] = ()) -> None:
        from google import genai
        from google.genai import types

        self.genai = genai
        # SWISH handles retries itself (below), so the SDK's own retry loop is off
        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=60_000, retry_options=types.HttpRetryOptions(attempts=1)
            ),
        )
        self.models = (model, *fallbacks)
        self.model = model  # the model actually answering (switches on persistent overload)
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

    RETRY_WAITS = (2.0, 5.0)  # seconds, for 429 / 5xx ("high demand") before falling back
    COOL_DOWN = 600.0  # an overloaded model is skipped for this long (per process)
    _down_until: ClassVar[dict[str, float]] = {}  # shared across clients on purpose

    def step(self) -> Step:
        from google.genai import errors

        resp: Any = None
        now = time.time()
        rest = self.models[self.models.index(self.model) :]
        candidates = [m for m in rest if self._down_until.get(m, 0.0) <= now] or [rest[-1]]
        for model in candidates:
            for i in range(len(self.RETRY_WAITS) + 1):
                try:
                    resp = self.client.models.generate_content(
                        model=model, contents=self.contents, config=self.config
                    )
                    self.model = model
                    break
                except Exception as exc:  # classified below
                    timeout = "timeout" in type(exc).__name__.lower()
                    code = getattr(exc, "code", 0) or 0
                    api_err = isinstance(exc, errors.ServerError | errors.ClientError)
                    if not (timeout or (api_err and (code == 429 or code >= 500))):
                        raise
                    if i < len(self.RETRY_WAITS):
                        time.sleep(self.RETRY_WAITS[i])
                    else:
                        GeminiClient._down_until[model] = time.time() + self.COOL_DOWN
            if resp is not None:
                break
        if resp is None:
            raise RuntimeError(f"all Gemini models overloaded: {', '.join(self.models)}")
        if resp.candidates and resp.candidates[0].content:
            self.contents.append(resp.candidates[0].content)
        calls = [Call(str(fc.name), dict(fc.args or {})) for fc in (resp.function_calls or [])]
        return Step(calls, None if calls else (resp.text or ""))

    def tool_results(self, results: list[tuple[str, Any]]) -> None:
        from google.genai import types

        parts = [types.Part.from_function_response(name=n, response={"result": r})
                 for n, r in results]  # fmt: skip
        self.contents.append(types.Content(role="user", parts=parts))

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
    fallbacks = tuple(m.strip() for m in s.gemini_fallback_models.split(",") if m.strip())
    client = GeminiClient(s.gemini_api_key.get_secret_value(), s.gemini_model, fallbacks)
    return client, s.gemini_model
