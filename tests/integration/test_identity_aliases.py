"""Reviewed player-id aliases (synthetic ids, not real players)."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from swish.db.models.ref import IdMatchQueue, PlayerIdMap, Source
from swish.ingest.sources.curated import identity
from swish.ingest.sources.nba_stats import players

pytestmark = pytest.mark.db

GOOD = """
aliases:
  - provider: nba_stats
    provider_key: "8000001"
    nba_person_id: 9100001
    name: Synthetic Alias
    evidence: [{sha256: abc, what: test}]
    approved_by: test
    approved_on: 2026-11-26
"""


def write(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "player_aliases.yaml"
    p.write_text(text)
    return p


def test_parse_requires_payload_evidence(tmp_path: Path) -> None:
    aliases, issues = identity.parse(write(tmp_path, GOOD))
    assert len(aliases) == 1 and not issues
    _, issues = identity.parse(write(tmp_path, GOOD.replace("sha256: abc, ", "")))
    assert issues and "raw payload" in issues[0].message


def test_load_maps_alias_and_resolves_queue(session: Session, tmp_path: Path) -> None:
    sid = session.scalar(select(Source.source_id).where(Source.source_key == "nba_stats"))
    assert sid is not None
    players.load(
        session, [players.PlayerRecord("9100001", "Synthetic Alias", 2017, 2018)], sid, None
    )
    session.add(
        IdMatchQueue(provider="nba_stats", provider_key="8000001", payload={}, status="pending")
    )
    session.flush()
    aliases, _ = identity.parse(write(tmp_path, GOOD))
    n, issues = identity.load(session, aliases)
    assert n == 1 and not issues
    anchor = session.scalar(
        select(PlayerIdMap.player_id).where(PlayerIdMap.provider_key == "9100001")
    )
    alias = session.scalar(
        select(PlayerIdMap.player_id).where(PlayerIdMap.provider_key == "8000001")
    )
    assert alias == anchor
    q = session.scalars(select(IdMatchQueue).where(IdMatchQueue.provider_key == "8000001")).one()
    assert q.status == "resolved" and q.candidate_player_id == anchor
    # Idempotent, and an unknown anchor blocks instead of creating a player.
    assert identity.load(session, aliases)[0] == 0
    missing = [identity.Alias("nba_stats", "8000002", 9199999, "Nobody", aliases[0].approved_on)]
    _, issues = identity.load(session, missing)
    assert issues and "not found" in issues[0].message
