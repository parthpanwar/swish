"""Load reviewed player-id aliases (``data/curated/identity/player_aliases.yaml``).

An alias maps an extra provider id (e.g. a Synergy player id) to the SWISH player already
anchored on that player's NBA person id. Each needs evidence and a recorded approval; the
anchor must already exist, so an alias can never create a player.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from swish.db.models.ref import IdMatchQueue, PlayerIdMap
from swish.db.upsert import upsert
from swish.ingest.sources.curated.common import Issue

MATCH_METHOD = "reviewed_alias"


@dataclass(frozen=True)
class Alias:
    provider: str
    provider_key: str
    nba_person_id: int
    name: str
    approved_on: date


def parse(path: Path) -> tuple[list[Alias], list[Issue]]:
    doc: dict[str, Any] = yaml.safe_load(path.read_text()) or {}
    out: list[Alias] = []
    issues: list[Issue] = []
    seen: set[tuple[str, str]] = set()
    for i, a in enumerate(doc.get("aliases") or []):
        where = f"{path.name} alias {i + 1}"
        missing = [
            k
            for k in ("provider", "provider_key", "nba_person_id", "name", "evidence",
                      "approved_by", "approved_on")
            if not a.get(k)
        ]  # fmt: skip
        if missing:
            issues.append(Issue("block", where, f"missing {missing}"))
            continue
        if not any(e.get("sha256") for e in a["evidence"]):
            issues.append(Issue("block", where, "evidence must cite at least one raw payload"))
            continue
        key = (str(a["provider"]), str(a["provider_key"]))
        if key in seen:
            issues.append(Issue("block", where, f"duplicate alias {key}"))
            continue
        seen.add(key)
        if str(a["provider_key"]) == str(a["nba_person_id"]):
            issues.append(Issue("block", where, "alias equals the anchor id"))
            continue
        out.append(Alias(key[0], key[1], int(a["nba_person_id"]), str(a["name"]), a["approved_on"]))
    return out, issues


def load(session: Session, aliases: list[Alias]) -> tuple[int, list[Issue]]:
    """Insert aliases whose anchor exists; resolve matching review-queue items."""
    issues: list[Issue] = []
    rows = []
    for a in aliases:
        pid = session.scalar(
            select(PlayerIdMap.player_id).where(
                PlayerIdMap.provider == "nba_stats",
                PlayerIdMap.provider_key == str(a.nba_person_id),
                PlayerIdMap.match_method == "anchor",
            )
        )
        if pid is None:
            issues.append(Issue("block", a.provider_key, f"anchor {a.nba_person_id} not found"))
            continue
        existing = session.scalar(
            select(PlayerIdMap.player_id).where(
                PlayerIdMap.provider == a.provider, PlayerIdMap.provider_key == a.provider_key
            )
        )
        if existing is not None and existing != pid:
            issues.append(
                Issue("block", a.provider_key, f"already mapped to player {existing}, not {pid}")
            )
            continue
        rows.append(
            {
                "player_id": pid,
                "provider": a.provider,
                "provider_key": a.provider_key,
                "match_method": MATCH_METHOD,
                "match_confidence": 1.0,
            }
        )
        session.execute(
            update(IdMatchQueue)
            .where(
                IdMatchQueue.provider == a.provider,
                IdMatchQueue.provider_key == a.provider_key,
                IdMatchQueue.status == "pending",
            )
            .values(status="resolved", candidate_player_id=pid, resolved_at=datetime.now(UTC))
        )
    res = upsert(
        session, PlayerIdMap.__table__, rows, ["provider", "provider_key"],
        ["player_id", "match_method", "match_confidence"],
    )  # fmt: skip
    return res.inserted + res.updated, issues
