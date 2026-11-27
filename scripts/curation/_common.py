"""Helpers shared by the per-team ledger scripts. See data/curated/contracts/README.md."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from swish.ingest.sources.curated.contracts import COLUMNS

ROOT = Path(__file__).resolve().parents[2]
ROOKIE_NOTE = (
    "Four-year rookie scale: two guaranteed seasons, then third- and fourth-year team options. "
    "Salaries not reported unless listed (published per-player figures that assume 120% of scale "
    "are excluded; the assumption layer applies the scale separately)."
)


def label(season_id: int) -> str:
    return f"{season_id}-{(season_id + 1) % 100:02d}"


def contract(
    key: str,
    person: int,
    team: int,
    *,
    ctype: str,
    seasons: list[dict[str, Any]],
    signed: str | None = None,
    via: str = "unknown",
    total: int | None = None,
    term_known: bool = True,
    recorded: str | None = None,
    notes: str = "",
) -> list[dict[str, Any]]:
    """seasons: dicts with season, src and optional salary, precision, guaranteed, option, decision."""
    return [
        {
            "contract_key": key,
            "nba_person_id": person,
            "nba_team_id": team,
            "signed_date": signed or "",
            "contract_type": ctype,
            "signed_via": via,
            "reported_total_value": total or "",
            "term_known": str(term_known).lower(),
            "season": s["season"],
            "base_salary": s.get("salary", ""),
            "salary_precision": s.get("precision", ""),
            "cap_hit": "",
            "guaranteed_amount": s.get("guaranteed", ""),
            "guarantee_date": "",
            "option_type": s.get("option", "none"),
            "option_decision": s.get("decision", ""),
            "trade_kicker_pct": "",
            "recorded_on": recorded or "",
            "source_url": s["src"],
            "notes": notes,
        }
        for s in seasons
    ]


def veteran_years(
    first: int,
    n: int,
    src: str,
    final_option: str = "unknown",
    final_decision: str = "",
    salaries: dict[int, tuple[int, str]] | None = None,
) -> list[dict[str, Any]]:
    """n consecutive seasons from ``first``. Under the CBA a veteran contract's option can only
    fall in its final season, so earlier seasons are 'none' and the final season gets
    ``final_option`` ('unknown' when the report doesn't say)."""
    out = []
    for i in range(n):
        sid = first + i
        row: dict[str, Any] = {"season": label(sid), "src": src}
        if i == n - 1:
            row["option"] = final_option
            if final_decision:
                row["decision"] = final_decision
        if salaries and sid in salaries:
            row["salary"], row["precision"] = salaries[sid]
        out.append(row)
    return out


def rookie(
    key: str,
    person: int,
    team: int,
    draft_year: int,
    src: str,
    *,
    signed: str | None = None,
    y3: tuple[str, str] = ("pending", ""),
    y4: tuple[str, str] = ("pending", ""),
    salaries: dict[int, tuple[int, str]] | None = None,
    notes: str = "",
) -> list[dict[str, Any]]:
    """y3/y4: (decision, source_url or '' for the contract source)."""
    seasons: list[dict[str, Any]] = []
    for i in range(4):
        sid = draft_year + i
        row: dict[str, Any] = {"season": label(sid), "src": src}
        if i >= 2:
            decision, dsrc = (y3, y4)[i - 2]
            row.update(option="team", decision=decision, src=dsrc or src)
        if salaries and sid in salaries:
            row["salary"], row["precision"] = salaries[sid]
        seasons.append(row)
    return contract(
        key,
        person,
        team,
        signed=signed,
        ctype="rookie_scale",
        via="rookie_scale",
        notes=" ".join(x for x in (ROOKIE_NOTE, notes) if x),
        seasons=seasons,
    )


def apply_season_salaries(rows: list[dict[str, Any]]) -> list[str]:
    """Set cited per-season salaries from ``season_salaries.SALARIES`` on matching rows.

    Returns the entries for this file's players that matched no row (stale entries)."""
    from season_salaries import SALARIES

    by_key = {(int(r["nba_person_id"]), r["season"]): r for r in rows}
    persons = {int(r["nba_person_id"]) for r in rows}
    unmatched = []
    for s in SALARIES:
        row = by_key.get((s["person"], s["season"]))
        if row is None:
            if s["person"] in persons:
                unmatched.append(f"{s['person']} {s['season']}")
            continue
        row["base_salary"] = s["salary"]
        row["salary_precision"] = s["precision"]
        row["source_url"] = s["src"]
        quote = f'{s["season"]} salary: "{s["quote"]}"'
        row["notes"] = f"{row['notes']} {quote}".strip() if row["notes"] else quote
    return unmatched


def write(name: str, rows: list[dict[str, Any]]) -> None:
    for miss in apply_season_salaries(rows):
        print(f"  season salary with no ledger row: {miss}")
    out = ROOT / "data/curated/contracts" / name
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows, {len({r['contract_key'] for r in rows})} contracts -> {out}")
