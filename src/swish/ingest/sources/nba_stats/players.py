"""``commonallplayers`` -> ``ref.players`` + ``ref.player_id_map``.

NBA Stats ``PERSON_ID`` is the identity anchor: every SWISH player is created from an NBA Stats
person, so this loader never fuzzy-matches. Birth date, height and draft info come later from
``commonplayerinfo`` (Phase 2), so they stay NULL here rather than being guessed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd
from nba_api.stats.endpoints import commonallplayers
from sqlalchemy import select
from sqlalchemy.orm import Session

from swish.db.models.ref import Player, PlayerIdMap
from swish.identity.names import normalize_name
from swish.ingest.sources.nba_stats.resultsets import parse_result_sets, require_columns
from swish.ingest.sources.nba_stats.transport import endpoint_request
from swish.ingest.transport import RequestSpec
from swish.seasons import season_label

PROVIDER = "nba_stats"
REQUIRED = {"PERSON_ID", "DISPLAY_FIRST_LAST", "FROM_YEAR", "TO_YEAR"}


def request(current_season_id: int) -> RequestSpec:
    endpoint, params = endpoint_request(
        commonallplayers.CommonAllPlayers,
        is_only_current_season=0,
        season=season_label(current_season_id),
    )
    return RequestSpec(endpoint, params, partition="all")


@dataclass(frozen=True)
class PlayerRecord:
    provider_key: str
    full_name: str
    from_year: int | None
    to_year: int | None


def _year(value: object) -> int | None:
    if value is None or (isinstance(value, float) and pd.isna(value)) or value == "":
        return None
    year = int(str(value))
    if not 1946 <= year <= 2100:
        raise ValueError(f"implausible year {value!r}")
    return year


def parse(doc: dict[str, Any]) -> list[PlayerRecord]:
    frames = parse_result_sets(doc)
    if "CommonAllPlayers" not in frames:
        raise KeyError(f"CommonAllPlayers not in result sets {sorted(frames)}")
    df = frames["CommonAllPlayers"]
    require_columns(df, REQUIRED, "commonallplayers")
    if df["PERSON_ID"].duplicated().any():
        raise ValueError("duplicate PERSON_ID in commonallplayers response")
    return [
        PlayerRecord(
            provider_key=str(int(str(row.PERSON_ID))),
            full_name=str(row.DISPLAY_FIRST_LAST).strip(),
            from_year=_year(row.FROM_YEAR),
            to_year=_year(row.TO_YEAR),
        )
        for row in df.itertuples(index=False)
    ]


@dataclass(frozen=True)
class LoadStats:
    inserted: int
    updated: int
    unchanged: int


def load(
    session: Session, records: list[PlayerRecord], source_id: int, run_id: int | None
) -> LoadStats:
    # Note: dict(result) would treat the Result as a mapping via .keys(); iterate rows instead.
    rows = session.execute(
        select(PlayerIdMap.provider_key, PlayerIdMap.player_id).where(
            PlayerIdMap.provider == PROVIDER
        )
    )
    existing: dict[str, int] = {key: pid for key, pid in rows}
    inserted = updated = unchanged = 0
    for rec in records:
        player_id = existing.get(rec.provider_key)
        if player_id is None:
            player = Player(
                full_name=rec.full_name,
                name_normalized=normalize_name(rec.full_name),
                from_year=rec.from_year,
                to_year=rec.to_year,
                source_id=source_id,
                ingestion_run_id=run_id,
            )
            session.add(player)
            session.flush()
            session.add(
                PlayerIdMap(
                    player_id=player.player_id,
                    provider=PROVIDER,
                    provider_key=rec.provider_key,
                    match_method="anchor",
                    match_confidence=1.0,
                )
            )
            inserted += 1
            continue
        player = session.get_one(Player, player_id)
        new = (rec.full_name, rec.from_year, rec.to_year)
        if (player.full_name, player.from_year, player.to_year) == new:
            unchanged += 1
            continue
        player.full_name, player.from_year, player.to_year = new
        player.name_normalized = normalize_name(rec.full_name)
        player.ingestion_run_id = run_id
        updated += 1
    session.flush()
    return LoadStats(inserted, updated, unchanged)
