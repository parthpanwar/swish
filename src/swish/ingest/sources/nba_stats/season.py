"""Season loaders: franchises, games, team/player game logs, player season box + advanced.

One season partition = (season_id, season_type) = four requests:
``leaguegamelog`` (T and P), ``leaguedashplayerstats`` (Base and Advanced, totals).

Play-in games (SeasonType 'PlayIn', from 2020-21) load as season type 'playin'.
Known gap: games started is not in leaguedashplayerstats and comes from box scores later.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date
from typing import Any

import pandas as pd
from nba_api.stats.endpoints import franchisehistory, leaguedashplayerstats, leaguegamelog
from sqlalchemy import ColumnElement, delete, literal_column, select, text
from sqlalchemy.dialects.postgresql import Range, insert
from sqlalchemy.orm import Session

from swish.db.models.ref import Franchise, IdMatchQueue, PlayerIdMap, Season, Team
from swish.db.models.stats import (
    ADVANCED_COLUMNS,
    BOX_COLUMNS,
    Game,
    PlayerAdvancedMetrics,
    PlayerGameLog,
    PlayerSeasonStats,
    TeamGameLog,
)
from swish.db.upsert import UpsertResult, upsert
from swish.ingest.errors import SchemaDriftError
from swish.ingest.sources.nba_stats.resultsets import parse_result_sets, require_columns
from swish.ingest.sources.nba_stats.transport import endpoint_request
from swish.ingest.transport import RequestSpec
from swish.seasons import SEASON_TYPES, season_label

PROVIDER = "nba_stats"
NBA_BOX = {c: c.upper() for c in BOX_COLUMNS}


def as_int(value: Any) -> int:
    return int(value)


def clean(value: Any) -> Any:
    """NaN/NA -> None and numpy scalars -> Python scalars, for database writes."""
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if value is pd.NA or value is pd.NaT:
        return None
    if hasattr(value, "item"):
        return clean(value.item())
    return value


# ---------------------------------------------------------------- requests


@dataclass(frozen=True)
class SeasonRequests:
    team_log: RequestSpec
    player_log: RequestSpec
    base: RequestSpec
    advanced: RequestSpec

    def all(self) -> list[RequestSpec]:
        return [self.team_log, self.player_log, self.base, self.advanced]


def season_requests(season_id: int, season_type: str, *, finalized: bool) -> SeasonRequests:
    label, stype = season_label(season_id), SEASON_TYPES[season_type]
    part = f"{season_id}_{season_type}"

    def spec(cls: Any, **kw: Any) -> RequestSpec:
        ep, params = endpoint_request(cls, season=label, season_type_all_star=stype, **kw)
        return RequestSpec(ep, params, partition=part, reuse_cache=finalized)

    return SeasonRequests(
        team_log=spec(leaguegamelog.LeagueGameLog, player_or_team_abbreviation="T"),
        player_log=spec(leaguegamelog.LeagueGameLog, player_or_team_abbreviation="P"),
        base=spec(
            leaguedashplayerstats.LeagueDashPlayerStats,
            measure_type_detailed_defense="Base",
            per_mode_detailed="Totals",
        ),
        advanced=spec(
            leaguedashplayerstats.LeagueDashPlayerStats,
            measure_type_detailed_defense="Advanced",
            per_mode_detailed="Totals",
        ),
    )


def franchise_request() -> RequestSpec:
    ep, params = endpoint_request(franchisehistory.FranchiseHistory)
    return RequestSpec(ep, params, partition="all")


# ---------------------------------------------------------------- franchises


def load_franchises(session: Session, doc: dict[str, Any]) -> UpsertResult:
    """Active franchises from NBA franchise history. The summary row for each TEAM_ID is the
    one spanning the most seasons; its city + name is the current identity."""
    df = parse_result_sets(doc)["FranchiseHistory"]
    require_columns(df, {"TEAM_ID", "TEAM_CITY", "TEAM_NAME", "YEARS"}, "franchisehistory")
    summary = df.sort_values("YEARS", ascending=False).drop_duplicates("TEAM_ID")
    rows = [
        {"nba_team_id": as_int(r.TEAM_ID), "canonical_name": f"{r.TEAM_CITY} {r.TEAM_NAME}"}
        for r in summary.itertuples(index=False)
    ]
    return upsert(session, Franchise.__table__, rows, ["nba_team_id"], ["canonical_name"])


# ---------------------------------------------------------------- parsing


@dataclass
class ParsedSeason:
    season_id: int
    season_type: str
    games: pd.DataFrame
    team_logs: pd.DataFrame
    player_logs: pd.DataFrame
    base: pd.DataFrame
    advanced: pd.DataFrame
    team_names: dict[int, tuple[str, str]] = field(
        default_factory=dict
    )  # nba_team_id -> (name, abbr)


def _first_frame(doc: dict[str, Any], where: str, required: set[str]) -> pd.DataFrame:
    df = next(iter(parse_result_sets(doc).values()))
    require_columns(df, required, where)
    return df


def parse_season(
    season_id: int,
    season_type: str,
    team_log: dict[str, Any],
    player_log: dict[str, Any],
    base: dict[str, Any],
    advanced: dict[str, Any],
) -> ParsedSeason:
    box_upper = set(NBA_BOX.values())
    tl = _first_frame(
        team_log,
        "team game log",
        {"GAME_ID", "TEAM_ID", "TEAM_ABBREVIATION", "TEAM_NAME", "GAME_DATE", "MATCHUP", "WL"}
        | box_upper,
    )
    pl = _first_frame(
        player_log, "player game log", {"GAME_ID", "TEAM_ID", "PLAYER_ID"} | box_upper
    )
    b = _first_frame(
        base, "base season stats", {"PLAYER_ID", "TEAM_COUNT", "GP", "W", "L", "AGE"} | box_upper
    )
    a = _first_frame(
        advanced, "advanced season stats", {"PLAYER_ID"} | {c.upper() for c in ADVANCED_COLUMNS}
    )

    tl = tl.copy()
    tl["is_home"] = tl["MATCHUP"].str.contains(" vs. ", regex=False)
    away = tl["MATCHUP"].str.contains(" @ ", regex=False)
    if not (tl["is_home"] ^ away).all():
        bad = tl.loc[~(tl["is_home"] ^ away), "MATCHUP"].head(3).tolist()
        raise SchemaDriftError(f"unrecognised MATCHUP format: {bad}")
    per_game = tl.groupby("GAME_ID")["is_home"].agg(["count", "sum"])
    # Normal game: one home row, one away row. Neutral site: both rows listed as visitors.
    neutral = per_game[(per_game["count"] == 2) & (per_game["sum"] == 0)].index
    malformed = per_game[(per_game["count"] != 2) | (per_game["sum"] > 1)]
    if len(malformed):
        raise SchemaDriftError(
            f"{len(malformed)} games without two team rows (one home or both neutral), "
            f"e.g. {malformed.index[:3].tolist()}"
        )
    home = tl[tl["is_home"]].set_index("GAME_ID")
    road = tl[~tl["is_home"] & ~tl["GAME_ID"].isin(neutral)].set_index("GAME_ID")
    games = pd.DataFrame(
        {
            "game_date": pd.to_datetime(home["GAME_DATE"]).dt.date,
            "is_neutral_site": False,
            "home_team": home["TEAM_ID"],
            "away_team": road.loc[home.index, "TEAM_ID"],
            "home_pts": home["PTS"],
            "away_pts": road.loc[home.index, "PTS"],
        }
    )
    # A game was played if either team row has a result or any minutes.
    played = (
        tl.assign(
            _p=tl["WL"].notna() & (tl["WL"].astype(str).str.strip() != "")
            | (tl["MIN"].fillna(0) > 0)
        )
        .groupby("GAME_ID")["_p"]
        .any()
    )
    if len(neutral):
        first = tl[tl["GAME_ID"].isin(neutral)].drop_duplicates("GAME_ID").set_index("GAME_ID")
        neutral_games = pd.DataFrame(
            {
                "game_date": pd.to_datetime(first["GAME_DATE"]).dt.date,
                "is_neutral_site": True,
                "home_team": None,
                "away_team": None,
                "home_pts": None,
                "away_pts": None,
            },
            index=first.index,
        )
        games = pd.concat([games, neutral_games])
    games["was_played"] = played.reindex(games.index).fillna(False).astype(bool)
    names = {
        as_int(r.TEAM_ID): (str(r.TEAM_NAME), str(r.TEAM_ABBREVIATION))
        for r in tl.drop_duplicates("TEAM_ID").itertuples(index=False)
    }
    return ParsedSeason(season_id, season_type, games, tl, pl, b, a, names)


# ---------------------------------------------------------------- loading


@dataclass
class SeasonLoadReport:
    season_id: int
    season_type: str
    games: UpsertResult = field(default_factory=UpsertResult)
    team_logs: UpsertResult = field(default_factory=UpsertResult)
    player_logs: UpsertResult = field(default_factory=UpsertResult)
    season_totals: UpsertResult = field(default_factory=UpsertResult)
    advanced: UpsertResult = field(default_factory=UpsertResult)
    team_splits: int = 0
    unresolved_players: set[str] = field(default_factory=set)
    unknown_teams: set[int] = field(default_factory=set)

    @property
    def revisions(self) -> int:
        return sum(
            r.updated
            for r in (
                self.games,
                self.team_logs,
                self.player_logs,
                self.season_totals,
                self.advanced,
            )
        )


def _maps(session: Session) -> tuple[dict[str, int], dict[int, int]]:
    players = {
        k: v
        for k, v in session.execute(
            select(PlayerIdMap.provider_key, PlayerIdMap.player_id).where(
                PlayerIdMap.provider == PROVIDER
            )
        )
    }
    franchises = {
        int(k): v
        for k, v in session.execute(select(Franchise.nba_team_id, Franchise.franchise_id))
        if k is not None
    }
    return players, franchises


def _prov(source_id: int, run_id: int | None) -> dict[str, Any]:
    return {"source_id": source_id, "ingestion_run_id": run_id, "quality_flag": "ok"}


def _box(row: Any) -> dict[str, Any]:
    return {c: clean(getattr(row, nba)) for c, nba in NBA_BOX.items()}


def _queue_unresolved(session: Session, keys: set[str], season_id: int, where: str) -> None:
    if not keys:
        return
    existing = set(
        session.scalars(
            select(IdMatchQueue.provider_key).where(
                IdMatchQueue.provider == PROVIDER, IdMatchQueue.status == "pending"
            )
        )
    )
    for key in sorted(keys - existing):
        session.add(
            IdMatchQueue(
                provider=PROVIDER,
                provider_key=key,
                payload={"season_id": season_id, "seen_in": where},
                status="pending",
            )
        )


def load_season(
    session: Session, parsed: ParsedSeason, source_id: int, run_id: int | None
) -> SeasonLoadReport:
    sid, stype = parsed.season_id, parsed.season_type
    report = SeasonLoadReport(sid, stype)
    prov = _prov(source_id, run_id)
    players, franchises = _maps(session)

    session.execute(
        insert(Season)
        .values(season_id=sid, label=season_label(sid))
        .on_conflict_do_nothing(index_elements=["season_id"])
    )

    def fid(nba_team_id: Any) -> int | None:
        f = franchises.get(int(nba_team_id))
        if f is None:
            report.unknown_teams.add(int(nba_team_id))
        return f

    def pid(person_id: Any) -> int | None:
        key = str(int(person_id))
        p = players.get(key)
        if p is None:
            report.unresolved_players.add(key)
        return p

    # games
    game_rows = []
    for game_id, g in parsed.games.iterrows():
        home = away = None
        if not g.is_neutral_site:
            home, away = fid(g.home_team), fid(g.away_team)
            if home is None or away is None:
                continue
        game_rows.append(
            {
                "game_id": str(game_id),
                "season_id": sid,
                "season_type": stype,
                "game_date": g.game_date,
                "is_neutral_site": bool(g.is_neutral_site),
                "was_played": bool(g.was_played),
                "home_franchise_id": home,
                "away_franchise_id": away,
                "home_pts": clean(g.home_pts),
                "away_pts": clean(g.away_pts),
                **prov,
            }
        )
    report.games = upsert(
        session,
        Game.__table__,
        game_rows,
        ["game_id"],
        [
            "game_date",
            "is_neutral_site",
            "was_played",
            "home_franchise_id",
            "away_franchise_id",
            "home_pts",
            "away_pts",
        ],
    )
    loaded_games = {r["game_id"] for r in game_rows}

    # team logs
    team_rows = []
    for r in parsed.team_logs.itertuples(index=False):
        f = fid(r.TEAM_ID)
        if f is None or str(r.GAME_ID) not in loaded_games:
            continue
        won = None if clean(r.WL) is None else r.WL == "W"
        team_rows.append(
            {
                "game_id": str(r.GAME_ID),
                "franchise_id": f,
                "is_home": bool(r.is_home),
                "won": won,
                **_box(r),
                **prov,
            }
        )
    report.team_logs = upsert(
        session,
        TeamGameLog.__table__,
        team_rows,
        ["game_id", "franchise_id"],
        ["is_home", "won", *BOX_COLUMNS],
    )

    # player logs
    player_rows = []
    for r in parsed.player_logs.itertuples(index=False):
        p, f = pid(r.PLAYER_ID), fid(r.TEAM_ID)
        if p is None or f is None or str(r.GAME_ID) not in loaded_games:
            continue
        player_rows.append(
            {"game_id": str(r.GAME_ID), "player_id": p, "franchise_id": f, **_box(r), **prov}
        )
    report.player_logs = upsert(
        session,
        PlayerGameLog.__table__,
        player_rows,
        ["game_id", "player_id"],
        ["franchise_id", *BOX_COLUMNS],
    )

    # season totals (all teams combined), as reported by NBA Stats
    total_rows = []
    for r in parsed.base.itertuples(index=False):
        p = pid(r.PLAYER_ID)
        if p is None:
            continue
        total_rows.append(
            {
                "player_id": p,
                "season_id": sid,
                "season_type": stype,
                "franchise_id": None,
                "is_multi_team_total": as_int(r.TEAM_COUNT) > 1,
                "age": clean(r.AGE),
                "gp": clean(r.GP),
                "w": clean(r.W),
                "l": clean(r.L),
                "blka": clean(getattr(r, "BLKA", None)),
                "pfd": clean(getattr(r, "PFD", None)),
                "dd2": clean(getattr(r, "DD2", None)),
                "td3": clean(getattr(r, "TD3", None)),
                **_box(r),
                **prov,
            }
        )
    scope: list[str | ColumnElement[Any]] = [
        "player_id",
        "season_id",
        "season_type",
        literal_column("COALESCE(franchise_id, 0)"),
    ]
    report.season_totals = upsert(
        session,
        PlayerSeasonStats.__table__,
        total_rows,
        scope,
        ["is_multi_team_total", "age", "gp", "w", "l", "blka", "pfd", "dd2", "td3", *BOX_COLUMNS],
    )

    # advanced
    adv_rows = []
    for r in parsed.advanced.itertuples(index=False):
        p = pid(r.PLAYER_ID)
        if p is None:
            continue
        values = {c: clean(getattr(r, c.upper())) for c in ADVANCED_COLUMNS}
        adv_rows.append({"player_id": p, "season_id": sid, "season_type": stype, **values, **prov})
    report.advanced = upsert(
        session,
        PlayerAdvancedMetrics.__table__,
        adv_rows,
        ["player_id", "season_id", "season_type"],
        list(ADVANCED_COLUMNS),
    )

    report.team_splits = derive_team_splits(session, sid, stype)
    rebuild_team_eras(session, parsed.team_names, sid, franchises, source_id, run_id)
    _queue_unresolved(session, report.unresolved_players, sid, f"{stype} game logs/season stats")
    return report


def derive_team_splits(session: Session, season_id: int, season_type: str) -> int:
    """Per-team season rows for each player, summed from game logs (source: swish_derived).
    Replaced wholesale each load so they always match the logs."""
    derived_source = session.scalar(
        text("SELECT source_id FROM ref.sources WHERE source_key = 'swish_derived'")
    )
    session.execute(
        delete(PlayerSeasonStats).where(
            PlayerSeasonStats.season_id == season_id,
            PlayerSeasonStats.season_type == season_type,
            PlayerSeasonStats.franchise_id.is_not(None),
        )
    )
    sums = ", ".join(f"SUM(pgl.{c})" for c in BOX_COLUMNS)
    result = session.execute(
        text(
            f"""
            INSERT INTO stats.player_season_stats
                (player_id, season_id, season_type, franchise_id, is_multi_team_total,
                 gp, w, l, {", ".join(BOX_COLUMNS)}, source_id, quality_flag)
            SELECT pgl.player_id, g.season_id, g.season_type, pgl.franchise_id, false,
                   COUNT(*), COUNT(*) FILTER (WHERE tgl.won), COUNT(*) FILTER (WHERE NOT tgl.won),
                   {sums}, :src, 'ok'
            FROM stats.player_game_logs pgl
            JOIN stats.games g ON g.game_id = pgl.game_id
            JOIN stats.team_game_logs tgl
              ON tgl.game_id = pgl.game_id AND tgl.franchise_id = pgl.franchise_id
            WHERE g.season_id = :season AND g.season_type = :stype
            GROUP BY pgl.player_id, g.season_id, g.season_type, pgl.franchise_id
            """
        ),
        {"src": derived_source, "season": season_id, "stype": season_type},
    )
    return int(result.rowcount or 0)  # type: ignore[attr-defined]


def rebuild_team_eras(
    session: Session,
    seen: dict[int, tuple[str, str]],
    season_id: int,
    franchises: dict[int, int],
    source_id: int,
    run_id: int | None,
) -> None:
    """Merge this season's (name, abbreviation) into each franchise's eras.

    Existing eras are expanded to one entry per season, this season is overlaid, and runs of
    consecutive seasons with the same identity are merged back into eras."""
    for nba_team_id, identity in seen.items():
        f = franchises.get(nba_team_id)
        if f is None:
            continue
        per_season: dict[int, tuple[str, str]] = {}
        for era in session.scalars(select(Team).where(Team.franchise_id == f)):
            for s in range(era.first_season_id, era.last_season_id + 1):
                per_season[s] = (era.name, era.abbreviation)
        per_season[season_id] = identity
        session.execute(delete(Team).where(Team.franchise_id == f))
        session.flush()
        runs: list[list[Any]] = []
        for s in sorted(per_season):
            if runs and runs[-1][2] == per_season[s] and runs[-1][1] == s - 1:
                runs[-1][1] = s
            else:
                runs.append([s, s, per_season[s]])
        for first, last, (name, abbr) in runs:
            session.add(
                Team(
                    franchise_id=f,
                    name=name,
                    abbreviation=abbr,
                    first_season_id=first,
                    last_season_id=last,
                    valid_during=Range(date(first, 7, 1), date(last + 1, 7, 1)),
                    source_id=source_id,
                    ingestion_run_id=run_id,
                )
            )
    session.flush()
