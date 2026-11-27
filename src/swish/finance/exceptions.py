"""Which salary-cap exceptions a team can use now, from its payroll and cited rules.

Rules come from ``data/curated/cba/exception_rules.yaml``; amounts and thresholds from the
cited ``finance.cba_parameters``. The payroll is the assumption-layer estimate with its
low-high range. An answer that depends on where in that range the real payroll sits is
reported as ``uncertain``.

**Status values:**
- ``available``: the full amount fits under its apron (or the team meets the condition);
- ``partial``: only up to the apron headroom fits;
- ``unavailable``: the team's position rules it out;
- ``uncertain``: the answer differs across the payroll range.

Prior use of exceptions this season isn't tracked, so every "available" means "available
if not already used".
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

RULES_PATH = (
    Path(__file__).resolve().parents[3] / "data" / "curated" / "cba" / "exception_rules.yaml"
)


@dataclass
class ExceptionStatus:
    name: str
    amount: int
    usable: int  # how much fits (0 if unavailable), at the payroll estimate
    status: str
    section: str
    reason: str


def _one(name: str, payroll: int, amount: int, th: dict[str, int]) -> tuple[str, int, str]:
    cap, first, second = th["salary_cap"], th["first_apron"], th["second_apron"]
    if name == "room_mle":
        return ("available", amount, "below the cap") if payroll < cap else (
            "unavailable", 0, "at or above the cap")  # fmt: skip
    if name == "taxpayer_mle":
        if payroll + amount <= first:
            return "unavailable", 0, "wouldn't be above the first apron after use"
        if payroll >= second:
            return "unavailable", 0, "at or above the second apron"
        fit = min(amount, second - payroll)
        return ("available" if fit == amount else "partial"), fit, "above the first apron"
    head = first - payroll  # non-taxpayer MLE and BAE hard-cap at the first apron
    if payroll < cap - amount:  # 6(n)(1): BAE and Non-Taxpayer MLE need cap-level salary
        return "unavailable", 0, "too far below the cap (6(n)(1)); room applies instead"
    if head <= 0:
        return "unavailable", 0, "at or above the first apron"
    fit = min(amount, head)
    return ("available" if fit == amount else "partial"), fit, "fits under the first apron"


def team_exceptions(
    payroll: int,
    low: int,
    high: int,
    amounts: dict[str, int],
    thresholds: dict[str, int],
    rules: dict[str, Any] | None = None,
) -> list[ExceptionStatus]:
    rules = rules or yaml.safe_load(RULES_PATH.read_text())
    out = []
    for name in ("non_taxpayer_mle", "taxpayer_mle", "room_mle", "bi_annual_exception"):
        if name not in amounts:
            continue
        amt = amounts[name]
        st, fit, why = _one(name, payroll, amt, thresholds)
        ends = {_one(name, p, amt, thresholds)[0] for p in (low, payroll, high)}
        if len(ends) > 1:
            st, why = "uncertain", f"depends on the payroll range ({why} at the estimate)"
        out.append(ExceptionStatus(name, amt, fit, st, rules[name]["section"], why))
    return out
