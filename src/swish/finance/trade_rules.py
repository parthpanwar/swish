"""Trade salary matching under the 2023 CBA (``data/curated/cba/trade_rules.yaml``).

For one team in a trade: given its pre-trade Team Salary, the salaries it sends out and the
salaries it takes back, which Traded Player Exceptions (Article VII 6(j)) would cover the
incoming salary, and which of those the apron rules (2(e)) allow.

Simplifications, stated so they aren't mistaken for the CBA:
- Apron Team Salary is approximated by Team Salary (the CBA counts some items differently).
- Room ("6(j)(1)(v)") is read as Salary Cap minus pre-trade Team Salary. The exact definition of
  room in that clause hasn't been checked word for word.
- Trades are simultaneous. A one-for-one Standard TPE is then not apron-gated: row F of
  2(e)(4) concerns a stored exception used after a later regular season.
- Not modelled: stored (non-simultaneous) Traded Player Exceptions. A team absorbing salary
  into a TPE from an earlier trade is reported illegal here. Real case: OKC took Nique
  Clifford (Nov. 8, 2026) with no outgoing salary while over the first apron; the Thunder's
  July 19, 2026 release says it "generated a trade exception". TPE amounts aren't curated yet.
- Also not modelled: aggregation timing (6(j)(4)),
  base-compensation and unprotected-salary adjustments (6(j)(5)-(6)), the post-season timing
  condition on row F, and Second Apron draft-pick freezes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import text
from sqlalchemy.orm import Session

EXPANDED_BASE_SEASON = 2023  # 6(j)(1)(iv): the 2023-24 Salary Cap is the denominator
RULES_PATH = Path(__file__).resolve().parents[3] / "data" / "curated" / "cba" / "trade_rules.yaml"


@dataclass(frozen=True)
class CapLevels:
    season_id: int
    salary_cap: int
    first_apron: int
    second_apron: int
    salary_cap_2023: int  # the denominator of the Expanded TPE fraction


@dataclass
class Option:
    exception: str
    section: str
    max_incoming: int
    apron: str | None
    allowed: bool
    reason: str = ""


@dataclass
class TeamCheck:
    outgoing: int
    incoming: int
    post_salary: int
    legal: bool
    covered_by: str | None
    options: list[Option] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def load_rules(path: Path = RULES_PATH) -> dict[str, Any]:
    doc: dict[str, Any] = yaml.safe_load(path.read_text())
    return doc


def check_team(
    pre_salary: int,
    outgoing: list[int],
    incoming: list[int],
    levels: CapLevels,
    rules: dict[str, Any] | None = None,
    stored_tpe: int = 0,
) -> TeamCheck:
    """``stored_tpe``: a Traded Player Exception the team holds from an earlier trade (dollars,
    user-supplied; not curated). It absorbs one incoming player up to the exception plus the
    allowance (6(j)(1)(i), non-simultaneous). Row F's timing rule (the exception used after
    the regular season in which it arose is First-Apron gated) isn't modelled."""
    rules = rules or load_rules()
    exc = rules["exceptions"]
    out, inc = sum(outgoing), sum(incoming)
    post = pre_salary - out + inc
    check = TeamCheck(out, inc, post, legal=False, covered_by=None)
    if inc == 0:
        check.legal, check.covered_by = True, "no_incoming_salary"
        check.notes.append("Takes back no salary, so there's nothing to match.")
        return check
    if post <= levels.salary_cap:
        check.legal, check.covered_by = True, "under_cap"
        check.notes.append("Team Salary stays at or below the Salary Cap after the trade.")
        return check

    allowance = int(rules["allowance"])
    if post > levels.first_apron:
        allowance = 0
        check.notes.append(
            "Above the First Apron after the trade: the $250,000 allowance is $0 (6(j)(3))."
        )
    apron_ceiling = {"first": levels.first_apron, "second": levels.second_apron}
    ar = rules["apron_restriction"]
    exempt_rows = (
        set(ar["transition_season_exempt_rows"])
        if levels.season_id == ar["transition_season"]
        else set()
    )
    row = {"standard": "F", "aggregated_standard": "H", "transition": "G", "expanded": "E"}

    def add(name: str, limit: float) -> None:
        apron = exc[name].get("apron")
        allowed, reason = True, ""
        if name == "standard":
            apron = (
                None  # row F covers a stored TPE used later; this engine checks simultaneous trades
            )
        if apron and post > apron_ceiling[apron] and row[name] not in exempt_rows:
            allowed = False
            reason = (
                f"post-trade salary would exceed the {apron.title()} Apron"
                f" (2(e)(4) row {row[name]})"
            )
        check.options.append(Option(name, exc[name]["section"], int(limit), apron, allowed, reason))

    if outgoing:
        if len(outgoing) == 1:
            add("standard", exc["standard"]["pct"] * out + allowance)
        else:
            add("aggregated_standard", exc["aggregated_standard"]["pct"] * out + allowance)
        if levels.season_id in exc["transition"]["seasons"]:
            add("transition", exc["transition"]["pct"] * out + allowance)
        scaled = rules["expanded_base"] * levels.salary_cap / levels.salary_cap_2023
        add(
            "expanded",
            max(min(2 * out + allowance, out + scaled + allowance), 1.25 * out + allowance),
        )
    if stored_tpe > 0 and len(incoming) == 1:
        check.options.append(
            Option(
                "stored_tpe", "6(j)(1)(i) non-simultaneous", stored_tpe + allowance, None, True, ""
            )
        )
    if pre_salary < levels.salary_cap:
        room = levels.salary_cap - pre_salary
        check.options.append(Option("room", exc["room"]["section"], room + allowance, None, True))

    fits = [o for o in check.options if o.allowed and inc <= o.max_incoming]
    if fits:
        best = max(fits, key=lambda o: o.max_incoming)
        check.legal, check.covered_by = True, best.exception
    return check


def check_trade(
    teams: dict[str, tuple[int, list[int], list[int]]],
    levels: CapLevels,
    rules: dict[str, Any] | None = None,
) -> dict[str, TeamCheck]:
    """``teams``: team -> (pre-trade salary, outgoing salaries, incoming salaries)."""
    rules = rules or load_rules()
    return {t: check_team(pre, o, i, levels, rules) for t, (pre, o, i) in teams.items()}


def levels_for(session: Session, season_id: int) -> CapLevels:
    """Cap levels for a season from ``finance.cba_parameters`` (KeyError if not curated)."""
    rows = session.execute(
        text(
            "SELECT season_id, parameter, value_usd FROM finance.cba_parameters"
            " WHERE parameter IN ('salary_cap', 'first_apron', 'second_apron')"
            " AND season_id IN (:s, :base)"
        ),
        {"s": season_id, "base": EXPANDED_BASE_SEASON},
    ).all()
    v = {(int(s), str(p)): int(x) for s, p, x in rows}
    return CapLevels(
        season_id,
        v[(season_id, "salary_cap")],
        v[(season_id, "first_apron")],
        v[(season_id, "second_apron")],
        v[(EXPANDED_BASE_SEASON, "salary_cap")],
    )


@dataclass
class CashCheck:
    limit: int
    used_after: int
    legal: bool
    reason: str = ""


def check_cash(
    cash_this_trade: int,
    cash_already_this_year: int,
    paying: bool,
    post_salary: int,
    levels: CapLevels,
    rules: dict[str, Any] | None = None,
) -> CashCheck:
    """8(a): cash paid plus received across a team's trades in one Salary Cap Year, not netted,
    is capped at 5.15% of that year's Salary Cap. A team paying cash may not end above the
    Second Apron (2(e)(4) row I; not enforced in 2023-24, 2(e)(5))."""
    rules = rules or load_rules()
    cash = rules["cash"]
    limit = round(float(cash["pct_of_cap"]) * levels.salary_cap)
    used = cash_already_this_year + cash_this_trade
    if used > limit:
        return CashCheck(limit, used, False, f"over the 8(a) limit of {limit:,}")
    ar = rules["apron_restriction"]
    exempt = (
        levels.season_id == ar["transition_season"] and "I" in ar["transition_season_exempt_rows"]
    )
    if paying and post_salary > levels.second_apron and not exempt:
        return CashCheck(limit, used, False, "a team above the Second Apron can't pay cash (row I)")
    return CashCheck(limit, used, True)
