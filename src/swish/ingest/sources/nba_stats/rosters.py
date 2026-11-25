"""``commonteamroster`` -> ``assets.roster_snapshots`` (one snapshot per fetch date).

``SUPPLEMENTAL_STATUS = 1`` is read as a two-way contract: on the 2026-27 Nets roster it marks
exactly the three players announced on two-way deals and no one else.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from nba_api.stats.endpoints import commonteamroster
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from swish.db.models.assets import RosterSnapshot
from swish.db.models.ref import PlayerIdMap, Season
from swish.db.upsert import upsert
from swish.ingest.sources.nba_stats.resultsets import parse_result_sets, require_columns
from swish.ingest.sources.nba_stats.season import as_int, clean
from swish.ingest.sources.nba_stats.transport import endpoint_request
from swish.ingest.transport import RequestSpec
from swish.seasons import season_label


def request(nba_team_id: int, season_id: int) -> RequestSpec:
    endpoint, params = endpoint_request(
        commonteamroster.CommonTeamRoster, team_id=nba_team_id, season=season_label(season_id)
    )
    return RequestSpec(endpoint, params, partition=f"{season_id}_{nba_team_id}")


@dataclass
class RosterReport:
    players: int = 0
    two_way: int = 0
    unresolved: set[str] = field(default_factory=set)


def load(
    session: Session,
    doc: dict[str, Any],
    franchise_id: int,
    season_id: int,
    as_of: date,
    source_id: int,
    run_id: int | None,
) -> RosterReport:
    df = parse_result_sets(doc)["CommonTeamRoster"]
    require_columns(df, {"PLAYER_ID", "SUPPLEMENTAL_STATUS", "HOW_ACQUIRED", "NUM"}, "roster")
    players = {
        k: v
        for k, v in session.execute(
            select(PlayerIdMap.provider_key, PlayerIdMap.player_id).where(
                PlayerIdMap.provider == "nba_stats"
            )
        )
    }
    session.execute(
        insert(Season)
        .values(season_id=season_id, label=season_label(season_id))
        .on_conflict_do_nothing(index_elements=["season_id"])
    )
    report = RosterReport()
    rows = []
    for r in df.itertuples(index=False):
        key = str(as_int(r.PLAYER_ID))
        pid = players.get(key)
        if pid is None:
            report.unresolved.add(key)
            continue
        status = "two_way" if as_int(clean(r.SUPPLEMENTAL_STATUS) or 0) == 1 else "standard"
        report.two_way += status == "two_way"
        rows.append(
            {
                "as_of": as_of,
                "player_id": pid,
                "season_id": season_id,
                "franchise_id": franchise_id,
                "roster_status": status,
                "how_acquired": clean(r.HOW_ACQUIRED),
                "jersey": clean(r.NUM),
                "source_id": source_id,
                "ingestion_run_id": run_id,
                "quality_flag": "ok",
            }
        )
    report.players = len(rows)
    upsert(
        session,
        RosterSnapshot.__table__,
        rows,
        ["as_of", "player_id"],
        ["season_id", "franchise_id", "roster_status", "how_acquired", "jersey"],
    )
    return report
