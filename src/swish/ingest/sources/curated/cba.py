"""Load ``data/curated/cba/parameters.yaml`` into ``finance.cba_parameters``."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from swish.db.models.finance import CBA_PARAMETERS, SOURCE_KINDS, CbaParameter
from swish.db.models.ref import Season
from swish.db.upsert import UpsertResult, upsert
from swish.ingest.sources.curated.common import Issue, is_url
from swish.seasons import season_label

# The 2023 CBA limits growth of the salary cap to 10% a season. A larger jump in the file is more
# likely a typo than a real figure, so it is flagged.
MAX_CAP_GROWTH = 0.10


@dataclass(frozen=True)
class ParamRecord:
    season_id: int
    parameter: str
    value_usd: int
    cba_version: str
    source_url: str
    source_kind: str
    verified_on: date
    notes: str | None = None


def parse(path: Path) -> tuple[list[ParamRecord], list[Issue]]:
    doc: dict[str, Any] = yaml.safe_load(path.read_text())
    issues: list[Issue] = []
    verified_on = doc.get("verified_on")
    if not isinstance(verified_on, date):
        issues.append(Issue("block", "verified_on", "missing or not a date"))
        verified_on = date.min
    records: list[ParamRecord] = []
    for season_id, block in (doc.get("seasons") or {}).items():
        version = block.get("cba_version")
        if not version:
            issues.append(Issue("block", f"{season_id}", "cba_version missing"))
        for name, entry in block.items():
            if name == "cba_version":
                continue
            where = f"{season_id}.{name}"
            if name not in CBA_PARAMETERS:
                issues.append(
                    Issue("block", where, f"unknown parameter (allowed: {CBA_PARAMETERS})")
                )
                continue
            value, source, kind = entry.get("value"), entry.get("source"), entry.get("kind")
            if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
                issues.append(
                    Issue(
                        "block", where, f"value must be a positive whole-dollar int, got {value!r}"
                    )
                )
                continue
            if not is_url(source):
                issues.append(Issue("block", where, "every value needs a source URL"))
                continue
            if kind not in SOURCE_KINDS:
                issues.append(Issue("block", where, f"kind must be one of {SOURCE_KINDS}"))
                continue
            records.append(
                ParamRecord(int(season_id), name, value, str(version), str(source), kind,
                            verified_on, entry.get("notes"))
            )  # fmt: skip
    issues.extend(validate(records))
    return records, issues


def validate(records: list[ParamRecord]) -> list[Issue]:
    by_season: dict[int, dict[str, int]] = {}
    for r in records:
        by_season.setdefault(r.season_id, {})[r.parameter] = r.value_usd
    issues: list[Issue] = []
    orderings = [
        ("salary_cap", "tax_level"),
        ("tax_level", "first_apron"),
        ("first_apron", "second_apron"),
        ("minimum_team_salary", "salary_cap"),
        ("taxpayer_mle", "room_mle"),
        ("room_mle", "non_taxpayer_mle"),
        ("bi_annual_exception", "non_taxpayer_mle"),
    ]
    for season, p in sorted(by_season.items()):
        for low, high in orderings:
            if low in p and high in p and not p[low] < p[high]:
                issues.append(Issue("block", f"{season}", f"expected {low} < {high}"))
        prev = by_season.get(season - 1, {}).get("salary_cap")
        # League figures are rounded to the thousand, so an exact 10% rise can read as 10.0001%.
        if prev and "salary_cap" in p and p["salary_cap"] / prev - 1 > MAX_CAP_GROWTH + 1e-4:
            growth = p["salary_cap"] / prev - 1
            issues.append(
                Issue("flag", f"{season}.salary_cap", f"grew {growth:.1%} vs prior season")
            )
    return issues


def load(session: Session, records: list[ParamRecord]) -> UpsertResult:
    for season_id in {r.season_id for r in records}:
        session.execute(
            insert(Season)
            .values(season_id=season_id, label=season_label(season_id))
            .on_conflict_do_nothing(index_elements=["season_id"])
        )
    rows = [r.__dict__ for r in records]
    return upsert(
        session,
        CbaParameter.__table__,
        rows,
        ["season_id", "parameter"],
        ["value_usd", "cba_version", "source_url", "source_kind", "verified_on", "notes"],
    )
