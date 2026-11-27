"""Rebuild ``finance.salary_estimates`` from the ledger (see estimates.py for the rules)."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import delete, text
from sqlalchemy.orm import Session

from swish.db.models.finance import SalaryEstimate
from swish.finance import estimates as est
from swish.seasons import season_label


@dataclass
class BuildReport:
    by_method: Counter[str] = field(default_factory=Counter)
    without_estimate: int = 0
    contract_years: int = 0
    declined: int = 0  # declined option seasons, deliberately left without an estimate


def build(session: Session) -> BuildReport:
    session.execute(delete(SalaryEstimate))
    scale = {
        (y, p, cy): s
        for y, p, cy, s in session.execute(
            text("SELECT draft_year, pick, contract_year, salary_120pct FROM finance.rookie_scale")
        )
    }
    min_scale = {
        (s, yos): sal
        for s, yos, sal in session.execute(
            text("SELECT season_id, years_of_service, salary_usd FROM finance.minimum_scale")
        )
    }
    caps = {
        s: cap
        for s, cap in session.execute(text("SELECT season_id, salary_cap FROM finance.cba_seasons"))
    }
    player_seasons: dict[int, set[int]] = defaultdict(set)
    for pid, s in session.execute(
        text("SELECT player_id, season_id FROM stats.player_season_stats")
    ):
        player_seasons[pid].add(s)

    rows = session.execute(
        text(
            """
            SELECT c.contract_id, c.contract_type, c.signed_via,
                   c.reported_total_value, c.term_known, c.notes,
                   y.contract_year_id, y.season_id, y.base_salary, y.salary_precision,
                   y.option_decision,
                   p.player_id, p.draft_year, p.draft_round, p.draft_number
            FROM finance.player_contracts c
            JOIN finance.contract_years y USING (contract_id)
            JOIN ref.players p USING (player_id)
            ORDER BY c.contract_id, y.season_id
            """
        )
    ).mappings()
    contracts: dict[int, list[Any]] = defaultdict(list)
    for r in rows:
        contracts[r["contract_id"]].append(r)

    report = BuildReport()
    for years in contracts.values():
        first = years[0]
        notes_lower = (first["notes"] or "").lower()
        found: dict[int, est.Estimate] = {}
        # A declined option season will never be paid: no estimate, and it is not "missing".
        declined = {y["contract_year_id"] for y in years if y["option_decision"] == "declined"}
        years = [y for y in years if y["contract_year_id"] not in declined]
        report.declined += len(declined)
        if not years:
            continue
        for y in years:
            if y["base_salary"] is not None:
                found[y["contract_year_id"]] = est.observed(y["base_salary"], y["salary_precision"])
        if first["contract_type"] == "two_way":
            for y in years:
                found.setdefault(y["contract_year_id"], est.two_way())
        if (
            first["contract_type"] == "rookie_scale"
            and first["draft_round"] == 1
            and first["draft_year"] == years[0]["season_id"]  # signed in the draft year
        ):
            for y in years:
                cy = y["season_id"] - first["draft_year"] + 1
                salary = scale.get((first["draft_year"], first["draft_number"], cy))
                if salary is not None and y["contract_year_id"] not in found:
                    found[y["contract_year_id"]] = est.rookie_scale(
                        salary, first["draft_number"], first["draft_year"]
                    )

        # Max salary contracts (supermax, designated rookie / Rose Rule)
        if "supermax" in notes_lower:
            start_season = years[0]["season_id"]
            cap_y1 = caps.get(start_season)
            if cap_y1 is not None:
                for y in years:
                    if y["contract_year_id"] not in found:
                        idx = y["season_id"] - start_season
                        found[y["contract_year_id"]] = est.max_salary(
                            cap_y1, idx, tier_share=0.35, basis_note="; 5-year supermax"
                        )
        elif "designated rookie" in notes_lower or "rose rule" in notes_lower:
            start_season = years[0]["season_id"]
            cap_y1 = caps.get(start_season)
            if cap_y1 is not None:
                for y in years:
                    if y["contract_year_id"] not in found:
                        idx = y["season_id"] - start_season
                        found[y["contract_year_id"]] = est.max_salary(
                            cap_y1,
                            idx,
                            # 25% is the base; 30% needs All-NBA/MVP criteria. Every 2026-27
                            # salary checked (Hoops Rumors' top-50 list) sat at the 25% base.
                            tier_share=0.25,
                            tier_range=(0.25, 0.30),
                            basis_note="; 25% base, up to 30% under the Rose Rule",
                        )

        # Minimum salary scale contracts
        if (
            first["contract_type"] == "minimum"
            or first["signed_via"] == "minimum"
            or "minimum" in notes_lower
        ):
            for y in years:
                if y["contract_year_id"] not in found:
                    yos = min(
                        10,
                        sum(
                            1
                            for prior_s in player_seasons[first["player_id"]]
                            if prior_s < y["season_id"]
                        ),
                    )
                    sal = min_scale.get((y["season_id"], yos))
                    if sal is not None:
                        found[y["contract_year_id"]] = est.minimum_scale(
                            sal, yos, season_label(y["season_id"])
                        )

        # Incentive split method for "up to $X with incentives"
        total = first["reported_total_value"]
        if total and first["term_known"] and "incentives" in notes_lower and "up to" in notes_lower:
            unknown = [y for y in years if y["contract_year_id"] not in found]
            if len(unknown) == len(years):
                splits = est.incentive_split(total, len(unknown))
                for y, split in zip(unknown, splits, strict=False):
                    found[y["contract_year_id"]] = split

        if total and first["term_known"]:
            unknown = [y for y in years if y["contract_year_id"] not in found]
            known = [found[y["contract_year_id"]] for y in years if y["contract_year_id"] in found]
            remaining = total - sum(e.estimate for e in known)
            uncertainty = est.rounding_half_unit(total) + sum(e.high - e.estimate for e in known)
            splits = est.split_total(remaining, len(unknown), uncertainty)
            for y, split in zip(unknown, splits, strict=False):
                found[y["contract_year_id"]] = split
        for y in years:
            report.contract_years += 1
            e: est.Estimate | None = found.get(y["contract_year_id"])
            if e is None:
                report.without_estimate += 1
                continue
            report.by_method[e.method] += 1
            session.add(
                SalaryEstimate(
                    contract_year_id=y["contract_year_id"],
                    method=e.method,
                    estimate_usd=e.estimate,
                    low_usd=e.low,
                    high_usd=e.high,
                    basis=e.basis,
                    assumption_version=est.ASSUMPTION_VERSION,
                )
            )
    session.flush()
    return report
