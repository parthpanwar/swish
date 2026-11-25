"""Load ``data/curated/cba/rookie_scale.yaml`` into ``finance.rookie_scale``."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from swish.db.models.finance import RookieScale
from swish.db.models.ref import Season
from swish.ingest.sources.curated.common import Issue, is_url
from swish.seasons import season_id_from_label, season_label


def parse(path: Path) -> tuple[list[dict[str, Any]], list[Issue]]:
    doc = yaml.safe_load(path.read_text())
    rows: list[dict[str, Any]] = []
    issues: list[Issue] = []
    if doc.get("percent_of_scale") != 120:
        issues.append(Issue("block", "percent_of_scale", "table must hold 120% figures"))
    for draft_year, block in (doc.get("drafts") or {}).items():
        where = f"draft {draft_year}"
        if not is_url(block.get("source")):
            issues.append(Issue("block", where, "needs a source URL"))
            continue
        seasons = [season_id_from_label(str(s)) for s in block.get("seasons", [])]
        if seasons != list(range(int(draft_year), int(draft_year) + 4)):
            issues.append(Issue("block", where, f"seasons must be the 4 starting {draft_year}"))
            continue
        picks = block.get("picks") or {}
        if sorted(picks) != list(range(1, 31)):
            issues.append(Issue("block", where, "needs exactly picks 1-30"))
        previous_first: int | None = None
        for pick in sorted(picks):
            amounts = picks[pick]
            if len(amounts) != 4 or any(not isinstance(a, int) or a <= 0 for a in amounts):
                issues.append(Issue("block", f"{where} pick {pick}", "needs 4 positive amounts"))
                continue
            if amounts != sorted(amounts):
                issues.append(Issue("block", f"{where} pick {pick}", "salaries must rise yearly"))
            if previous_first is not None and amounts[0] >= previous_first:
                issues.append(
                    Issue("block", f"{where} pick {pick}", "must be below the pick before")
                )
            previous_first = amounts[0]
            for i, amount in enumerate(amounts):
                rows.append(
                    {
                        "draft_year": int(draft_year),
                        "pick": int(pick),
                        "contract_year": i + 1,
                        "season_id": seasons[i],
                        "salary_120pct": amount,
                        "source_url": block["source"],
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
    session.execute(delete(RookieScale))
    if rows:
        session.execute(insert(RookieScale).values(rows))
    return len(rows)
