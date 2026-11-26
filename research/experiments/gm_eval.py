"""AI GM evaluation (docs/05 §5.12): questions with checkable answers. Expected answers are
computed from the database at run time, so they stay correct as data updates.

Metrics:
- factual accuracy: the answer contains an expected string;
- grounding failure rate: the final answer is not grounded (target < 1%, Phase 6 exit);
- repair rate, tool calls per question, seconds per question.

Run: ``uv run python -m research.experiments.gm_eval`` (needs SWISH_GEMINI_API_KEY or
GEMINI_API_KEY). Writes research/reports/gm_eval.json.
"""

from __future__ import annotations

import json
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.db.engine import session_factory
from swish.gm import agent
from swish.gm import tools as t

Check = Callable[[Session], list[str]]


def _team_names(s: Session, abbrs: list[str]) -> list[str]:
    out = list(abbrs)
    for a in abbrs:
        row = s.execute(
            text(
                "SELECT f.canonical_name FROM ref.teams t"
                " JOIN ref.franchises f USING (franchise_id)"
                " WHERE t.abbreviation = :a LIMIT 1"
            ),
            {"a": a},
        ).first()
        if row:
            out.append(str(row[0]))
            out.append(str(row[0]).split()[-1])  # "Celtics"
    return out


def most_cap_space(s: Session) -> list[str]:
    teams = [x for x in t.list_teams(s) if x["cap_space_estimate"] is not None]
    best = max(teams, key=lambda x: x["cap_space_estimate"])
    return _team_names(s, [best["team"]])


def highest_payroll(s: Session) -> list[str]:
    teams = [x for x in t.list_teams(s) if x["payroll_estimate"] is not None]
    return _team_names(s, [max(teams, key=lambda x: x["payroll_estimate"])["team"]])


def title_favourite(s: Session) -> list[str]:
    o = t.season_outlook(s)
    return _team_names(s, [max(o["teams"], key=lambda x: x["p_title"])["team"]])


def most_wins(s: Session) -> list[str]:
    o = t.season_outlook(s)
    return _team_names(s, [max(o["teams"], key=lambda x: x["wins_mean"])["team"]])


def fewest_wins(s: Session) -> list[str]:
    o = t.season_outlook(s)
    return _team_names(s, [min(o["teams"], key=lambda x: x["wins_mean"])["team"]])


def best_surplus(s: Session) -> list[str]:
    return [t.contract_surplus(s, "best", 1)[0]["player"]]


def worst_surplus(s: Session) -> list[str]:
    return [t.contract_surplus(s, "worst", 1)[0]["player"]]


def top_undervalued(s: Session) -> list[str]:
    return [t.most_undervalued(s, 2025, 1)[0]["player"]]


def draft_no(name: str) -> Check:
    def f(s: Session) -> list[str]:
        pid = t.search_players(s, name)[0]["player_id"]
        p = t.player_profile(s, pid)
        n = p["draft"]["number"]
        return [f"No. {n}", f"#{n}", f"{n}th", f"{n}st", f"{n}nd", f"{n}rd", f"pick {n}"]

    return f


def team_of(name: str) -> Check:
    def f(s: Session) -> list[str]:
        team = t.search_players(s, name)[0]["team"]
        return _team_names(s, [team]) if team else ["not on a roster"]

    return f


def salary_of(name: str) -> Check:
    def f(s: Session) -> list[str]:
        pid = t.search_players(s, name)[0]["player_id"]
        team = t.search_players(s, name)[0]["team"]
        line = next(x for x in t.team_payroll(s, team)["players"] if x["player_id"] == pid)
        m = line["salary"] / 1e6
        return [f"{m:.1f}M", f"{m:.2f}M", f"{m:.1f} million", f"{line['salary']:,}"]

    return f


def legal_trade(s: Session) -> list[str]:
    return ["legal"]


QUESTIONS: list[tuple[str, Check]] = [
    ("Which team has the most cap space this season?", most_cap_space),
    ("Which team has the highest payroll in 2026-27?", highest_payroll),
    ("Who is the title favourite according to SWISH's simulation?", title_favourite),
    ("Which team is projected to win the most games this season?", most_wins),
    ("Which team is projected to win the fewest games this season?", fewest_wins),
    ("Which player has the best contract value (surplus) in 2026-27?", best_surplus),
    ("Which player has the most overpaid contract in 2026-27 by SWISH's surplus model?",
     worst_surplus),
    ("Who was the most undervalued player in 2025-26?", top_undervalued),
    ("What pick was Victor Wembanyama in the draft?", draft_no("Wembanyama")),
    ("What pick was Nikola Jokić in the draft?", draft_no("Jokić")),
    ("Which team does Derrick White play for?", team_of("Derrick White")),
    ("Which team does Kon Knueppel play for?", team_of("Knueppel")),
    ("How much does Derrick White earn this season?", salary_of("Derrick White")),
    ("How much does Coby White earn in 2026-27?", salary_of("Coby White")),
    ("Is a trade of Derrick White for Coby White between Boston and Charlotte legal under the "
     "CBA?", legal_trade),
    ("What are San Antonio's odds of making the playoffs this season?",
     lambda s: _team_names(s, ["SAS"])),
    ("What is Washington's chance at the No. 1 pick in 2027?", lambda s: ["0%", "0.0%", "zero",
                                                                          "can't", "cannot"]),
    ("Who are Victor Wembanyama's most similar players?",
     lambda s: [c["name"] for c in t.player_profile(
         s, t.search_players(s, "Wembanyama")[0]["player_id"])["similar"]]),
    ("What archetype is Derrick White?",
     lambda s: [a["label"] for a in t.player_profile(
         s, t.search_players(s, "Derrick White")[0]["player_id"])["archetypes"][:1] if a["label"]]),
    ("How will the Spurs look over the next five seasons?", lambda s: ["speculative", "assum"]),
]  # fmt: skip


def main() -> None:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(QUESTIONS)
    client, model = agent.gemini_from_settings()
    rows: list[dict[str, Any]] = []
    with session_factory()() as s:
        names = agent.player_names(s)
        for q, chk in QUESTIONS[:limit]:
            expected = chk(s)
            try:
                a = agent.ask(s, q, client, names=names, model_name=model)
            except RuntimeError as exc:  # every model overloaded: record it, keep going
                rows.append(
                    {
                        "question": q,
                        "expected_any": expected[:6],
                        "correct": False,
                        "grounded": True,
                        "repaired": False,
                        "tool_calls": 0,
                        "seconds": 0,
                        "model": "",
                        "ungrounded": [],
                        "answer": "",
                        "error": str(exc),
                    }
                )
                print(f"ERR {q}: {exc}")
                continue
            ans = a.answer.lower()
            correct = any(e.lower() in ans for e in expected if e)
            rows.append({
                "question": q, "expected_any": expected[:6], "correct": correct,
                "grounded": a.grounded, "repaired": a.repaired, "tool_calls": len(a.trace),
                "seconds": a.seconds, "model": a.model, "ungrounded": a.report.ungrounded_numbers
                + a.report.ungrounded_names, "answer": a.answer,
            })  # fmt: skip
            print(f"{'OK ' if correct else 'XX '}{'G' if a.grounded else 'U'} {q}")
            time.sleep(1)
    n = len(rows)
    report = {
        "model": model, "models_used": sorted({r["model"] for r in rows}), "questions": n,
        "errors": sum(1 for r in rows if r.get("error")),
        "accuracy": round(sum(r["correct"] for r in rows) / n, 3),
        "accuracy_answered": round(
            sum(r["correct"] for r in rows) / max(1, sum(not r.get("error") for r in rows)), 3
        ),
        "grounding_failure_rate": round(sum(not r["grounded"] for r in rows) / n, 3),
        "repair_rate": round(sum(r["repaired"] for r in rows) / n, 3),
        "mean_tool_calls": round(sum(r["tool_calls"] for r in rows) / n, 2),
        "mean_seconds": round(sum(r["seconds"] for r in rows) / n, 1),
        "rows": rows,
    }  # fmt: skip
    Path("research/reports/gm_eval.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
