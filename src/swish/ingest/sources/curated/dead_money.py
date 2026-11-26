"""Load curated dead money entries from data/curated/cba/dead_money.yaml into finance.dead_money."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from swish.db.models.finance import DEAD_MONEY_KINDS, DeadMoney
from swish.db.models.ref import PlayerIdMap, Source, Team
from swish.ingest.sources.curated.common import Issue, is_url


@dataclass(frozen=True)
class DeadMoneyRecord:
    franchise_abbr: str
    nba_person_id: int
    season_id: int
    dead_money_kind: str
    amount_usd: int
    source_url: str
    notes: str | None = None


def parse(path: Path) -> tuple[list[DeadMoneyRecord], list[Issue]]:
    doc: dict[str, Any] = yaml.safe_load(path.read_text()) or {}
    issues: list[Issue] = []
    records: list[DeadMoneyRecord] = []
    entries = doc.get("dead_money", [])
    if not isinstance(entries, list):
        issues.append(Issue("block", "dead_money", "must be a list of records"))
        return records, issues

    for i, entry in enumerate(entries):
        where = f"dead_money[{i}]"
        franchise = entry.get("team")
        person = entry.get("nba_person_id")
        season = entry.get("season_id")
        kind = entry.get("kind")
        amount = entry.get("amount_usd")
        source = entry.get("source_url")
        notes = entry.get("notes")

        if not franchise or not isinstance(franchise, str):
            issues.append(Issue("block", where, "team abbreviation required"))
            continue
        if not isinstance(person, int) or person <= 0:
            issues.append(Issue("block", where, "nba_person_id must be positive int"))
            continue
        if not isinstance(season, int) or season < 2000:
            issues.append(Issue("block", where, "season_id must be valid year"))
            continue
        if kind not in DEAD_MONEY_KINDS:
            issues.append(
                Issue("block", where, f"kind must be one of {DEAD_MONEY_KINDS}, got {kind!r}")
            )
            continue
        if not isinstance(amount, int) or amount < 0:
            issues.append(Issue("block", where, "amount_usd must be non-negative int"))
            continue
        if not is_url(source):
            issues.append(Issue("block", where, "source_url must be valid URL"))
            continue

        records.append(
            DeadMoneyRecord(
                franchise_abbr=franchise.upper(),
                nba_person_id=person,
                season_id=season,
                dead_money_kind=kind,
                amount_usd=amount,
                source_url=source,
                notes=notes,
            )
        )
    return records, issues


def load(session: Session, records: list[DeadMoneyRecord]) -> int:
    source_id = session.execute(
        select(Source.source_id).filter_by(source_key="curated")
    ).scalar_one()

    # Map team abbreviations to franchise_id
    abbr_map = {
        row[0]: row[1]
        for row in session.execute(select(Team.abbreviation, Team.franchise_id)).all()
    }

    person_map = {
        int(row[0]): row[1]
        for row in session.execute(
            select(PlayerIdMap.provider_key, PlayerIdMap.player_id).filter_by(provider="nba_stats")
        ).all()
        if row[0].isdigit()
    }

    rows = []
    for r in records:
        fid = abbr_map.get(r.franchise_abbr)
        if not fid:
            raise LookupError(f"unknown franchise abbreviation {r.franchise_abbr}")
        pid = person_map.get(r.nba_person_id)
        if not pid:
            raise LookupError(f"unknown nba person id {r.nba_person_id}")

        rows.append(
            {
                "franchise_id": fid,
                "player_id": pid,
                "season_id": r.season_id,
                "dead_money_kind": r.dead_money_kind,
                "amount_usd": r.amount_usd,
                "notes": r.notes,
                "source_url": r.source_url,
                "source_id": source_id,
            }
        )

    session.execute(delete(DeadMoney))
    if rows:
        session.execute(insert(DeadMoney).values(rows))
    return len(rows)
