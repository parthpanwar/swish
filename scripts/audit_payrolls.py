"""Payroll audit: how much of each team's 2026-27 payroll is observed, assumed or missing.

Writes docs/audits/payroll-2026-27.md. Run after `swish curated load` and the surplus rebuild:
    uv run python scripts/audit_payrolls.py
"""

from __future__ import annotations

from collections import Counter
from datetime import date
from pathlib import Path

from sqlalchemy import text

from swish.db.engine import session_factory
from swish.finance.payroll import OBSERVED, team_payroll

SEASON = 2026
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "audits" / "payroll-2026-27.md"

METHOD_WORDS = {
    "observed_exact": "observed (exact)",
    "observed_rounded": "observed (rounded)",
    "reported_total_split": "total known, split evenly",
    "rookie_scale": "rookie scale at 120%",
    "minimum_scale": "minimum-salary scale",
    "max_salary": "max-salary rule",
    "incentive_split": "incentives split",
    None: "missing",
}


def m(x: int | None) -> str:
    return "none" if x is None else f"${x / 1e6:,.2f}M"


def main() -> None:
    with session_factory()() as session:
        teams = (
            session.execute(
                text(
                    "SELECT abbreviation FROM ref.teams "
                    "WHERE :s BETWEEN first_season_id AND last_season_id ORDER BY 1"
                ),
                {"s": SEASON},
            )
            .scalars()
            .all()
        )
        rows, methods, wide = [], Counter(), []
        for abbr in teams:
            try:
                p = team_payroll(session, abbr, SEASON)
            except LookupError:
                continue
            std = [ln for ln in p.lines if ln.roster_status != "two_way"]
            obs = [ln for ln in std if ln.method in OBSERVED]
            miss = [ln for ln in std if ln.estimate is None]
            for ln in std:
                methods[ln.method] += 1
                if ln.low is not None and ln.high is not None and ln.high - ln.low > 0:
                    wide.append((ln.high - ln.low, abbr, ln))
            rows.append(
                (
                    abbr,
                    len(std),
                    len(obs),
                    len(std) - len(obs) - len(miss),
                    len(miss),
                    p.observed_total,
                    p.dead_money_total,
                    p.total(),
                    p.total("low"),
                    p.total("high"),
                )
            )

    lines = [
        "# Payroll audit, 2026-27",
        "",
        f"_Generated {date.today().isoformat()} by `scripts/audit_payrolls.py`. "
        "Two-way players excluded (they count $0)._",
        "",
        "Observed = a salary stated on a cited page. Assumed = a labelled rule from the assumption "
        "layer (`finance/estimates.py`), with a range. Missing = rostered with no ledger entry.",
        "",
        "## By team",
        "",
        "| Team | Lines | Observed | Assumed | Missing | Observed $ | Dead money | Estimate "
        "| Range | Range width |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for a, n, o, s, mi, ot, dm, est, lo, hi in sorted(rows, key=lambda r: -(r[9] - r[8])):
        lines.append(
            f"| {a} | {n} | {o} | {s} | {mi} | {m(ot)} | {m(dm)} | {m(est)} "
            f"| {m(lo)} to {m(hi)} | {m(hi - lo)} |"
        )
    total = sum(methods.values())
    lines += ["", "## Lines by method", "", "| Method | Lines | Share |", "|---|---:|---:|"]
    for k, v in methods.most_common():
        lines.append(f"| {METHOD_WORDS.get(k, k)} | {v} | {v / total:.0%} |")
    lines += [
        "",
        "## 25 widest assumed lines (where a cited per-season salary would help most)",
        "",
        "| Team | Player | Method | Estimate | Range | Source |",
        "|---|---|---|---:|---:|---|",
    ]
    for _, a, ln in sorted(wide, key=lambda w: -w[0])[:25]:
        lines.append(
            f"| {a} | {ln.player} | {METHOD_WORDS.get(ln.method, ln.method)} | {m(ln.estimate)} | "
            f"{m(ln.low)} to {m(ln.high)} | {ln.source_url or 'none'} |"
        )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
