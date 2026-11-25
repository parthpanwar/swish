"""Per-player season tables for NBA tracking, hustle and shot-zone families.

Columns are fixed and typed. They were surveyed from every regular season 1996-97 to 2026-27,
and the column sets never changed. Values are NBA Stats' own measurements, all teams combined.
Before a metric's probed first season the endpoint returns 0 rather than null; the loader stores
NULL there (see docs/04-ingestion-strategy.md §4.8).
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    Table,
    Text,
    func,
)

from swish.db.models.base import Base
from swish.db.models.mixins import QUALITY_FLAGS


@dataclass(frozen=True)
class FamilySpec:
    family: str  # matches the coverage probe family (metric keys nba_stats.<family>.<col>)
    table: str
    columns: tuple[str, ...]  # NBA column names, stored lower-cased


FAMILIES: tuple[FamilySpec, ...] = (
    FamilySpec("tracking_drives", "player_tracking_drives", (
        "DRIVES", "DRIVE_FGM", "DRIVE_FGA", "DRIVE_FG_PCT", "DRIVE_FTM", "DRIVE_FTA",
        "DRIVE_FT_PCT", "DRIVE_PTS", "DRIVE_PTS_PCT", "DRIVE_PASSES", "DRIVE_PASSES_PCT",
        "DRIVE_AST", "DRIVE_AST_PCT", "DRIVE_TOV", "DRIVE_TOV_PCT", "DRIVE_PF", "DRIVE_PF_PCT",
    )),
    FamilySpec("tracking_passing", "player_tracking_passing", (
        "PASSES_MADE", "PASSES_RECEIVED", "AST", "FT_AST", "SECONDARY_AST", "POTENTIAL_AST",
        "AST_PTS_CREATED", "AST_ADJ", "AST_TO_PASS_PCT", "AST_TO_PASS_PCT_ADJ",
    )),
    FamilySpec("tracking_possessions", "player_tracking_possessions", (
        "POINTS", "TOUCHES", "FRONT_CT_TOUCHES", "TIME_OF_POSS", "AVG_SEC_PER_TOUCH",
        "AVG_DRIB_PER_TOUCH", "PTS_PER_TOUCH", "ELBOW_TOUCHES", "POST_TOUCHES", "PAINT_TOUCHES",
        "PTS_PER_ELBOW_TOUCH", "PTS_PER_POST_TOUCH", "PTS_PER_PAINT_TOUCH",
    )),
    FamilySpec("tracking_catchshoot", "player_tracking_catch_shoot", (
        "CATCH_SHOOT_FGM", "CATCH_SHOOT_FGA", "CATCH_SHOOT_FG_PCT", "CATCH_SHOOT_PTS",
        "CATCH_SHOOT_FG3M", "CATCH_SHOOT_FG3A", "CATCH_SHOOT_FG3_PCT", "CATCH_SHOOT_EFG_PCT",
    )),
    FamilySpec("tracking_pullupshot", "player_tracking_pull_up", (
        "PULL_UP_FGM", "PULL_UP_FGA", "PULL_UP_FG_PCT", "PULL_UP_PTS", "PULL_UP_FG3M",
        "PULL_UP_FG3A", "PULL_UP_FG3_PCT", "PULL_UP_EFG_PCT",
    )),
    FamilySpec("tracking_rebounding", "player_tracking_rebounding", (
        "OREB", "OREB_CONTEST", "OREB_UNCONTEST", "OREB_CONTEST_PCT", "OREB_CHANCES",
        "OREB_CHANCE_PCT", "OREB_CHANCE_DEFER", "OREB_CHANCE_PCT_ADJ", "AVG_OREB_DIST",
        "DREB", "DREB_CONTEST", "DREB_UNCONTEST", "DREB_CONTEST_PCT", "DREB_CHANCES",
        "DREB_CHANCE_PCT", "DREB_CHANCE_DEFER", "DREB_CHANCE_PCT_ADJ", "AVG_DREB_DIST",
        "REB", "REB_CONTEST", "REB_UNCONTEST", "REB_CONTEST_PCT", "REB_CHANCES",
        "REB_CHANCE_PCT", "REB_CHANCE_DEFER", "REB_CHANCE_PCT_ADJ", "AVG_REB_DIST",
    )),
    # STL/BLK/DREB in this family duplicate the box score and are not stored again.
    FamilySpec("tracking_defense", "player_tracking_rim_defense", (
        "DEF_RIM_FGM", "DEF_RIM_FGA", "DEF_RIM_FG_PCT",
    )),
    FamilySpec("tracking_speeddistance", "player_tracking_speed_distance", (
        "DIST_FEET", "DIST_MILES", "DIST_MILES_OFF", "DIST_MILES_DEF", "AVG_SPEED",
        "AVG_SPEED_OFF", "AVG_SPEED_DEF",
    )),
    FamilySpec("hustle", "player_hustle", (
        "CONTESTED_SHOTS", "CONTESTED_SHOTS_2PT", "CONTESTED_SHOTS_3PT", "DEFLECTIONS",
        "CHARGES_DRAWN", "SCREEN_ASSISTS", "SCREEN_AST_PTS", "OFF_LOOSE_BALLS_RECOVERED",
        "DEF_LOOSE_BALLS_RECOVERED", "LOOSE_BALLS_RECOVERED", "PCT_LOOSE_BALLS_RECOVERED_OFF",
        "PCT_LOOSE_BALLS_RECOVERED_DEF", "OFF_BOXOUTS", "DEF_BOXOUTS",
        "BOX_OUT_PLAYER_TEAM_REBS", "BOX_OUT_PLAYER_REBS", "BOX_OUTS", "PCT_BOX_OUTS_OFF",
        "PCT_BOX_OUTS_DEF", "PCT_BOX_OUTS_TEAM_REB", "PCT_BOX_OUTS_REB",
    )),
    FamilySpec("shot_locations", "player_shot_zones", tuple(
        f"{zone}__{stat}"
        for zone in ("restricted_area", "in_the_paint_non_ra", "mid_range", "left_corner_3",
                     "right_corner_3", "corner_3", "above_the_break_3", "backcourt")
        for stat in ("FGM", "FGA", "FG_PCT")
    )),
)  # fmt: skip

BY_FAMILY = {f.family: f for f in FAMILIES}


def _table(spec: FamilySpec) -> Table:
    flags = ", ".join(f"'{f}'" for f in QUALITY_FLAGS)
    return Table(
        spec.table,
        Base.metadata,
        Column("player_id", Integer, ForeignKey("ref.players.player_id"), primary_key=True),
        Column("season_id", SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True),
        Column("season_type", Text, primary_key=True),
        *(Column(c.lower(), Numeric) for c in spec.columns),
        Column("source_id", SmallInteger, ForeignKey("ref.sources.source_id"), nullable=False),
        Column("ingestion_run_id", BigInteger, ForeignKey("raw_meta.ingestion_runs.run_id")),
        Column("ingested_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
        Column("quality_flag", Text, nullable=False, server_default="ok"),
        CheckConstraint("season_type IN ('regular', 'playoffs')", name="season_type"),
        CheckConstraint(f"quality_flag IN ({flags})", name="quality_flag"),
        schema="stats",
    )


TABLES: dict[str, Table] = {spec.family: _table(spec) for spec in FAMILIES}
