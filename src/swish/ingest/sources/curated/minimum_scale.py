"""Load ``data/curated/cba/minimum_scale.yaml`` into ``finance.minimum_scale``."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from swish.db.models.finance import MinimumScale
from swish.db.models.ref import Season
from swish.ingest.sources.curated.common import Issue, is_url
from swish.seasons import season_label


def parse(path: Path) -> tuple[list[dict[str, Any]], list[Issue]]:
    doc = yaml.safe_load(path.read_text())
    rows: list[dict[str, Any]] = []
    issues: list[Issue] = []

    verified_on = doc.get("verified_on")
    if not isinstance(verified_on, date):
        issues.append(Issue("block", "verified_on", "missing or not a date"))

    for season_id, block in (doc.get("seasons") or {}).items():
        where = f"season {season_id}"
        source = block.get("source")
        if not is_url(source):
            issues.append(Issue("block", where, "needs a source URL"))
            continue
        scale = block.get("scale") or {}
        if sorted(scale) != list(range(11)):
            issues.append(Issue("block", where, "needs exactly years of service 0-10"))
            continue
        for yos in range(11):
            amount = scale[yos]
            if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
                issues.append(Issue("block", f"{where} yos {yos}", "must be a positive int"))
                continue
            rows.append(
                {
                    "season_id": int(season_id),
                    "years_of_service": yos,
                    "salary_usd": amount,
                    "source_url": str(source),
                }
            )
    return rows, issues


def load(session: Session, rows: list[dict[str, Any]]) -> int:
    for season_id in sorted({r["season_id"] for r in rows}):
        session.execute(
            insert(Season)
            .values(season_id=season_id, label=season_label(season_id))
            .on_conflict_do_nothing(index_elements=["season_id"])
        )
    session.execute(delete(MinimumScale))
    if rows:
        session.execute(insert(MinimumScale).values(rows))
    return len(rows)
