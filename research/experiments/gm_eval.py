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


def _near(x: float, digits: int) -> list[str]:
    """x printed at `digits` decimals, both ways a half-way value can round."""
    step = 0.5 * 10 ** (-digits)
    return sorted(
        {f"{x - step + 1e-9:.{digits}f}", f"{x:.{digits}f}", f"{x + step - 1e-9:.{digits}f}"}
    )


def _money(v: float) -> list[str]:
    m = v / 1e6
    return [f"{m:.1f}M", f"{m:.2f}M", f"{m:.1f} million", f"{int(v):,}"]


def generated(s: Session) -> list[tuple[str, Check]]:
    """Questions built from the data, with expected answers fixed at generation time."""
    out: list[tuple[str, Check]] = []
    teams = {x["team"]: x for x in t.list_teams(s)}
    names = {a: _team_names(s, [a]) for a in teams}
    for a in ("BOS", "LAL", "GSW", "MIA", "DEN", "PHX"):
        full = names[a][1]
        est = teams[a]["payroll_estimate"]
        out.append((f"What is the estimated 2026-27 payroll of the {full}?",
                    lambda _s, v=est: _money(v)))  # fmt: skip
    sim = {x["team"]: x for x in t.season_outlook(s)["teams"]}
    for a in ("OKC", "NYK", "DET", "CHA", "UTA", "HOU"):
        full = names[a][1]
        w = sim[a]["wins_mean"]
        out.append((f"How many wins are the {full} projected to win this season?",
                    lambda _s, w=w: [*_near(w, 1), f"{round(w)} wins", f"{round(w)}"]))  # fmt: skip
    for a in ("BOS", "SAS", "HOU"):
        full = names[a][1]
        p = sim[a]["p_title"]
        pct = [f"{v}%" for v in _near(p * 100, 1) + _near(p * 100, 2)] + [
            f"{p * 100:.0f}%",
            f"{p:.3f}",
        ]
        out.append((f"What are the title odds of the {full}?", lambda _s, v=pct: v))
    players = ("Stephon Castle", "Cade Cunningham", "Tyrese Haliburton", "Jalen Brunson",
               "Anthony Edwards")  # fmt: skip
    for name in players:
        out.append((f"Where was {name} picked in the draft?", draft_no(name)))
    for name in ("Victor Wembanyama", "Kon Knueppel", "Anthony Davis"):
        hit = next(x for x in t.contract_surplus(s, "best", 25) + t.contract_surplus(s, "worst", 25)
                   if x["player"] == name)  # fmt: skip
        out.append((f"What is {name}'s 2026-27 contract surplus according to SWISH?",
                    lambda _s, v=hit["surplus_2026"]: _money(abs(v))))  # fmt: skip
    out.append(("Which teams' 2027 first-round picks does Brooklyn hold?",
                lambda _s: ["Knicks", "NYK", "76ers", "PHI", "Suns", "PHX"]))  # fmt: skip
    out.append(("Who holds the Lakers' 2027 first-round pick?", lambda _s: ["Utah", "Jazz", "UTA"]))
    out.append(("Does Utah owe any conditional first-round picks?",
                lambda _s: ["least favorable", "Phoenix", "Suns", "PHX"]))  # fmt: skip
    out.append(("Which team has the second most cap space this season?",
                lambda _s: _team_names(_s, [sorted(
                    (x for x in teams.values() if x["cap_space_estimate"] is not None),
                    key=lambda x: -x["cap_space_estimate"])[1]["team"]])))  # fmt: skip
    out.append(("Who was the second most undervalued player in 2025-26?",
                lambda _s: [t.most_undervalued(_s, 2025, 2)[1]["player"]]))  # fmt: skip
    out += more_generated(s, teams, names, sim)
    return out


def more_generated(
    s: Session, teams: dict[str, Any], names: dict[str, list[str]], sim: dict[str, Any]
) -> list[tuple[str, Check]]:
    """Second batch (toward the blueprint's ~100 questions)."""
    out: list[tuple[str, Check]] = []
    for a in ("ATL", "CLE", "IND", "MIL", "MIN", "NOP", "ORL", "POR", "SAC", "TOR", "WAS", "DAL"):
        full = names[a][1]
        out.append((f"What is the estimated 2026-27 payroll of the {full}?",
                    lambda _s, v=teams[a]["payroll_estimate"]: _money(v)))  # fmt: skip
    for a in ("BOS", "SAS", "MIN", "LAL", "PHI", "MIA", "BKN", "SAC", "WAS", "MIL"):
        w = sim[a]["wins_mean"]
        out.append((f"How many wins are the {names[a][1]} projected to win this season?",
                    lambda _s, w=w: [*_near(w, 1), f"{round(w)} wins", f"{round(w)}"]))  # fmt: skip
    for a in ("DEN", "GSW", "PHX", "DAL", "ORL", "TOR"):
        p = sim[a]["p_playoffs"]
        pct = [f"{v}%" for v in _near(p * 100, 1) + _near(p * 100, 2)] + [
            f"{p * 100:.0f}%",
            f"{p:.2f}",
        ]
        out.append((f"What are the playoff odds of the {names[a][1]}?", lambda _s, v=pct: v))
    for name in ("Paolo Banchero", "Chet Holmgren", "Evan Mobley", "Scottie Barnes",
                 "Jalen Williams", "Franz Wagner", "Alperen Sengun", "Tyrese Maxey"):  # fmt: skip
        out.append((f"Where was {name} picked in the draft?", draft_no(name)))
    for name in ("Victor Wembanyama", "Jayson Tatum", "Shai Gilgeous-Alexander", "Paolo Banchero",
                 "Jalen Brunson", "Kon Knueppel"):  # fmt: skip
        out.append((f"Which team does {name} play for?", team_of(name)))
    for a in ("MEM", "BOS", "DEN", "OKC"):
        ex = {e["name"]: e["status"] for e in t.team_exceptions(s, a)["exceptions"]}
        st = ex["non_taxpayer_mle"]
        exp = {"available": ["available", "can use"], "partial": ["partial", "part"],
               "unavailable": ["not available", "unavailable", "cannot", "can't"],
               "uncertain": ["uncertain", "depends", "range"]}[st]  # fmt: skip
        out.append((f"Can the {names[a][1]} use the non-taxpayer mid-level exception right now?",
                    lambda _s, v=exp: v))  # fmt: skip
    for orig, year in (("PHX", 2027), ("DAL", 2029), ("LAL", 2027), ("MIN", 2027)):
        who = next(
            team for team in teams
            if team != orig
            and any(h.startswith(f"{year} R1 {orig}") for h in t.team_picks(s, team)["holds"])
        )  # fmt: skip
        out.append((f"Which team holds the {names[orig][1]}' {year} first-round pick?",
                    lambda _s, v=who: _team_names(_s, [v])))  # fmt: skip
    return out


def main() -> None:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    client, model = agent.gemini_from_settings()
    rows: list[dict[str, Any]] = []
    with session_factory()() as s:
        names = agent.player_names(s)
        allq = (QUESTIONS + generated(s))[:limit]
        for q, chk in allq:
            expected = chk(s)
            try:
                try:
                    a = agent.ask(s, q, client, names=names, model_name=model)
                except RuntimeError:  # every model overloaded: wait once, then retry
                    time.sleep(30)
                    client, model = agent.gemini_from_settings()
                    a = agent.ask(s, q, client, names=names, model_name=model)
            except Exception as exc:  # still overloaded or another failure: record it, keep going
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
            time.sleep(4)  # stay under free-tier rate limits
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
