"""Synergy play types (``synergyplaytypes``, 2012-13 on) and defensive matchups
(``leagueseasonmatchups``, 2016-17 on; 2016-17 is a partial sample).

Play types: one request per season x season type x side x play type. The source lists only
player-team rows above its own possession threshold (10 possessions in 2025-26), so a missing
row means "below threshold", never zero. Rows are per team: a traded player has one per team.

Matchups: one request per season x season type (about 150k offence-defence pairs, ~20 MB).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd
from nba_api.stats.endpoints import leagueseasonmatchups, synergyplaytypes
from sqlalchemy.orm import Session

from swish.db.models.matchups import GROUPINGS, PLAY_TYPES, DefensiveMatchup, PlayerPlayType
from swish.db.upsert import UpsertResult, upsert
from swish.ingest.sources.nba_stats.resultsets import parse_result_sets, require_columns
from swish.ingest.sources.nba_stats.season import clean
from swish.ingest.sources.nba_stats.transport import endpoint_request
from swish.ingest.transport import RequestSpec
from swish.seasons import SEASON_TYPES, season_label

PLAY_TYPE_FIRST_SEASON = 2012  # probed 2026-11-26: 2010-11 and 2011-12 return no rows
MATCHUP_FIRST_SEASON = 2017
# A finished regular season has 123k-142k offence-defence pairs (2017-18 to 2025-26). Fewer than
# this means a partial sample (2016-17 has 3,515 pairs), so its rows are flagged 'suspect'.
MATCHUP_MIN_PAIRS_REGULAR = 50_000
# Full playoffs have 3.8k-4.6k pairs (2017-18 to 2025-26); 2016-17 playoffs have 171.
MATCHUP_MIN_PAIRS_PLAYOFFS = 1_000

# Defensive play-type data exists only for these (NBA Stats returns nothing for the rest).
DEFENSIVE_PLAY_TYPES = (
    "Isolation", "PRBallHandler", "PRRollman", "Postup", "Spotup", "Handoff", "OffScreen",
)  # fmt: skip

PLAY_TYPE_METRICS = {
    "GP": "gp", "POSS": "poss", "POSS_PCT": "poss_pct", "PPP": "ppp", "PTS": "pts",
    "FGM": "fgm", "FGA": "fga", "FGMX": "fgmx", "FG_PCT": "fg_pct", "EFG_PCT": "efg_pct",
    "FT_POSS_PCT": "ft_poss_pct", "TOV_POSS_PCT": "tov_poss_pct", "SF_POSS_PCT": "sf_poss_pct",
    "PLUSONE_POSS_PCT": "plusone_poss_pct", "SCORE_POSS_PCT": "score_poss_pct",
    "PERCENTILE": "percentile",
}  # fmt: skip

MATCHUP_METRICS = {
    "GP": "gp", "PARTIAL_POSS": "partial_poss", "PLAYER_PTS": "player_pts",
    "TEAM_PTS": "team_pts", "MATCHUP_AST": "matchup_ast", "MATCHUP_TOV": "matchup_tov",
    "MATCHUP_BLK": "matchup_blk", "MATCHUP_FGM": "matchup_fgm", "MATCHUP_FGA": "matchup_fga",
    "MATCHUP_FG3M": "matchup_fg3m", "MATCHUP_FG3A": "matchup_fg3a",
    "MATCHUP_FTM": "matchup_ftm", "MATCHUP_FTA": "matchup_fta", "HELP_BLK": "help_blk",
    "HELP_FGM": "help_fgm", "HELP_FGA": "help_fga", "SFL": "sfl",
    "MATCHUP_TIME_SEC": "matchup_sec",
}  # fmt: skip


def play_type_combos() -> list[tuple[str, str]]:
    """(play_type, grouping) pairs that NBA Stats publishes."""
    out = [(p, "offensive") for p in PLAY_TYPES]
    out += [(p, "defensive") for p in DEFENSIVE_PLAY_TYPES]
    assert all(g in GROUPINGS for _, g in out)
    return out


def play_type_request(
    season_id: int, season_type: str, play_type: str, grouping: str, *, finalized: bool
) -> RequestSpec:
    ep, params = endpoint_request(
        synergyplaytypes.SynergyPlayTypes,
        season=season_label(season_id),
        season_type_all_star=SEASON_TYPES[season_type],
        play_type_nullable=play_type,
        type_grouping_nullable=grouping,
        player_or_team_abbreviation="P",
        per_mode_simple="Totals",
    )
    return RequestSpec(ep, params, partition=f"{season_id}_{season_type}", reuse_cache=finalized)


def matchup_request(season_id: int, season_type: str, *, finalized: bool) -> RequestSpec:
    ep, params = endpoint_request(
        leagueseasonmatchups.LeagueSeasonMatchups,
        season=season_label(season_id),
        season_type_playoffs=SEASON_TYPES[season_type],
        per_mode_simple="Totals",
    )
    if season_type == "playoffs":
        # nba_api doesn't send PORound; without it the playoffs row set is empty. 0 = all rounds.
        params["PORound"] = "0"
    return RequestSpec(
        ep, params, partition=f"{season_id}_{season_type}", reuse_cache=finalized, timeout=120
    )


@dataclass
class LoadReport:
    rows: UpsertResult = field(default_factory=UpsertResult)
    source_rows: int = 0
    unresolved_players: set[str] = field(default_factory=set)
    unknown_teams: set[int] = field(default_factory=set)
    unexpected_values: list[str] = field(default_factory=list)


def _prov(source_id: int, run_id: int | None) -> dict[str, Any]:
    return {"source_id": source_id, "ingestion_run_id": run_id, "quality_flag": "ok"}


def parse_play_types(doc: dict[str, Any]) -> pd.DataFrame:
    df = next(iter(parse_result_sets(doc).values()))
    if df.empty:
        return df
    require_columns(
        df, {"PLAYER_ID", "TEAM_ID", "PLAY_TYPE", "TYPE_GROUPING", *PLAY_TYPE_METRICS}, "playtypes"
    )
    return df


def load_play_types(
    session: Session,
    df: pd.DataFrame,
    season_id: int,
    season_type: str,
    play_type: str,
    grouping: str,
    players: dict[str, int],
    franchises: dict[int, int],
    source_id: int,
    run_id: int | None,
) -> LoadReport:
    rep = LoadReport(source_rows=len(df))
    rows: dict[tuple[int, int], dict[str, Any]] = {}
    for rec in df.to_dict("records"):
        if str(rec["PLAY_TYPE"]) != play_type or str(rec["TYPE_GROUPING"]).lower() != grouping:
            rep.unexpected_values.append(f"{rec['PLAY_TYPE']}/{rec['TYPE_GROUPING']}")
            continue
        pid = players.get(str(int(rec["PLAYER_ID"])))
        fid = franchises.get(int(rec["TEAM_ID"]))
        if pid is None:
            rep.unresolved_players.add(str(int(rec["PLAYER_ID"])))
        if fid is None:
            rep.unknown_teams.add(int(rec["TEAM_ID"]))
        if pid is None or fid is None:
            continue
        rows[(pid, fid)] = {
            "player_id": pid,
            "season_id": season_id,
            "season_type": season_type,
            "franchise_id": fid,
            "play_type": play_type,
            "type_grouping": grouping,
            **{col: clean(rec[src]) for src, col in PLAY_TYPE_METRICS.items()},
            **_prov(source_id, run_id),
        }
    keys = ["player_id", "season_id", "season_type", "franchise_id", "play_type", "type_grouping"]
    rep.rows = upsert(
        session, PlayerPlayType.__table__, list(rows.values()), keys,
        [*PLAY_TYPE_METRICS.values(), "quality_flag"],
    )  # fmt: skip
    return rep


def matchups_partial(season_type: str, finalized: bool, pairs: int) -> bool:
    floor = MATCHUP_MIN_PAIRS_REGULAR if season_type == "regular" else MATCHUP_MIN_PAIRS_PLAYOFFS
    return finalized and pairs < floor


def parse_matchups(doc: dict[str, Any]) -> pd.DataFrame:
    df = next(iter(parse_result_sets(doc).values()))
    if df.empty:
        return df
    require_columns(df, {"OFF_PLAYER_ID", "DEF_PLAYER_ID", *MATCHUP_METRICS}, "matchups")
    return df


def load_matchups(
    session: Session,
    df: pd.DataFrame,
    season_id: int,
    season_type: str,
    players: dict[str, int],
    source_id: int,
    run_id: int | None,
    *,
    partial: bool = False,
) -> LoadReport:
    rep = LoadReport(source_rows=len(df))
    flag = "suspect" if partial else "ok"
    rows = []
    for rec in df.to_dict("records"):
        off = players.get(str(int(rec["OFF_PLAYER_ID"])))
        dfn = players.get(str(int(rec["DEF_PLAYER_ID"])))
        for raw, pid in ((rec["OFF_PLAYER_ID"], off), (rec["DEF_PLAYER_ID"], dfn)):
            if pid is None:
                rep.unresolved_players.add(str(int(raw)))
        if off is None or dfn is None:
            continue
        rows.append(
            {
                "season_id": season_id,
                "season_type": season_type,
                "off_player_id": off,
                "def_player_id": dfn,
                **{col: clean(rec[src]) for src, col in MATCHUP_METRICS.items()},
                **_prov(source_id, run_id),
                "quality_flag": flag,
            }
        )
    rep.rows = upsert(
        session, DefensiveMatchup.__table__, rows,
        ["season_id", "season_type", "off_player_id", "def_player_id"],
        [*MATCHUP_METRICS.values(), "quality_flag"],
    )  # fmt: skip
    return rep
