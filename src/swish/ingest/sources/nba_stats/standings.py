"""NBA ``leaguestandingsv3`` -> ref.team_seasons (conference and division by season)."""

from __future__ import annotations

from typing import Any

from nba_api.stats.endpoints import leaguestandingsv3
from sqlalchemy.orm import Session

from swish.db.models.ref import TeamSeason
from swish.db.upsert import upsert
from swish.ingest.errors import SchemaDriftError
from swish.ingest.sources.nba_stats.transport import endpoint_request
from swish.ingest.transport import RequestSpec
from swish.seasons import season_label


def request(season_id: int) -> RequestSpec:
    ep, params = endpoint_request(
        leaguestandingsv3.LeagueStandingsV3, season=season_label(season_id),
        season_type="Regular Season", league_id="00",
    )  # fmt: skip
    return RequestSpec(ep, params, partition=str(season_id))


def parse(doc: dict[str, Any]) -> list[tuple[int, str, str | None]]:
    try:
        rs = doc["resultSets"][0]
        h = {k: i for i, k in enumerate(rs["headers"])}
        return [
            (int(r[h["TeamID"]]), str(r[h["Conference"]]), r[h["Division"]] or None)
            for r in rs["rowSet"]
        ]
    except (KeyError, IndexError, TypeError) as exc:
        raise SchemaDriftError(f"standings: unexpected shape ({exc})") from exc


def load(
    session: Session,
    rows: list[tuple[int, str, str | None]],
    season_id: int,
    franchises: dict[int, int],
    source_id: int,
    run_id: int | None,
) -> int:
    vals = [
        {"season_id": season_id, "franchise_id": franchises[t], "conference": c, "division": d,
         "source_id": source_id, "ingestion_run_id": run_id}
        for t, c, d in rows if t in franchises
    ]  # fmt: skip
    upsert(session, TeamSeason.__table__, vals, ["season_id", "franchise_id"],
           ["conference", "division", "ingestion_run_id"])  # fmt: skip
    return len(vals)
