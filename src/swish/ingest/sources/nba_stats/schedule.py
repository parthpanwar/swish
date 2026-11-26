"""NBA league schedule (``scheduleleaguev2``) -> unplayed regular-season games in stats.games.

Only game ids starting "002" (regular season; NBA Cup group and knockout games count, the Cup
final is "006" and doesn't). Played games already come from the game logs and aren't touched:
schedule rows are inserted with ``was_played = false`` and no scores, and existing ids are left
alone.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.ingest.errors import SchemaDriftError
from swish.ingest.transport import RequestSpec
from swish.seasons import season_label

ENDPOINT = "scheduleleaguev2"


def request(season_id: int) -> RequestSpec:
    return RequestSpec(
        ENDPOINT, {"LeagueID": "00", "Season": season_label(season_id)}, partition=str(season_id)
    )


@dataclass(frozen=True)
class ScheduledGame:
    game_id: str
    game_date: date
    home_team_id: int
    away_team_id: int
    is_neutral: bool


def parse(doc: dict[str, Any]) -> list[ScheduledGame]:
    try:
        dates = doc["leagueSchedule"]["gameDates"]
    except (KeyError, TypeError) as exc:
        raise SchemaDriftError(f"schedule: unexpected shape ({exc})") from exc
    out = []
    for d in dates:
        for g in d.get("games", []):
            gid = str(g["gameId"])
            if not gid.startswith("002"):
                continue
            out.append(
                ScheduledGame(
                    gid, date.fromisoformat(str(g["gameDateEst"])[:10]),
                    int(g["homeTeam"]["teamId"]), int(g["awayTeam"]["teamId"]),
                    bool(g.get("isNeutral", False)),
                )
            )  # fmt: skip
    return out


def load(
    session: Session,
    games: list[ScheduledGame],
    season_id: int,
    franchises: dict[int, int],
    source_id: int,
    run_id: int | None,
) -> int:
    rows = [
        {
            "g": g.game_id, "s": season_id, "d": g.game_date,
            "h": franchises[g.home_team_id], "a": franchises[g.away_team_id],
            "n": g.is_neutral, "src": source_id, "run": run_id,
        }
        for g in games
        if g.home_team_id in franchises and g.away_team_id in franchises
    ]  # fmt: skip
    if not rows:
        return 0
    res = session.execute(
        text(
            "INSERT INTO stats.games (game_id, season_id, season_type, game_date,"
            " home_franchise_id, away_franchise_id, is_neutral_site, was_played, source_id,"
            " ingestion_run_id) VALUES (:g, :s, 'regular', :d, :h, :a, :n, false, :src, :run)"
            " ON CONFLICT (game_id) DO NOTHING"
        ),
        rows,
    )
    return int(getattr(res, "rowcount", 0) or 0)
