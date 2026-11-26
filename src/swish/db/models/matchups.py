"""Synergy play types and defensive matchups, both as published by NBA Stats.

These are NBA's own figures stored as observed values (``synergyplaytypes`` from 2012-13,
``leagueseasonmatchups`` from 2016-17, partial that season). Coverage starts are probed,
not assumed: seasons the endpoint returns no rows for are simply absent.
"""

from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Numeric, SmallInteger, Text
from sqlalchemy.orm import Mapped, mapped_column

from swish.db.models.base import Base
from swish.db.models.mixins import ProvenanceMixin, quality_check

PLAY_TYPES = (
    "Isolation", "Transition", "PRBallHandler", "PRRollman", "Postup", "Spotup",
    "Handoff", "Cut", "OffScreen", "OffRebound", "Misc",
)  # fmt: skip
GROUPINGS = ("offensive", "defensive")
SEASON_TYPE_CHECK = "season_type IN ('regular', 'playoffs')"


class PlayerPlayType(ProvenanceMixin, Base):
    """One player x team x play type x side. A traded player has one row per team."""

    __tablename__ = "player_play_types"
    __table_args__ = (
        CheckConstraint(SEASON_TYPE_CHECK, name="season_type"),
        CheckConstraint("type_grouping IN ('offensive', 'defensive')", name="grouping"),
        CheckConstraint("fgm <= fga", name="makes"),
        Index("ix_player_play_types_season", "season_id", "player_id"),
        quality_check(),
        {"schema": "stats"},
    )

    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"), primary_key=True)
    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True
    )
    season_type: Mapped[str] = mapped_column(Text, primary_key=True)
    franchise_id: Mapped[int] = mapped_column(
        ForeignKey("ref.franchises.franchise_id"), primary_key=True
    )
    play_type: Mapped[str] = mapped_column(Text, primary_key=True)
    type_grouping: Mapped[str] = mapped_column(Text, primary_key=True)
    gp: Mapped[int | None] = mapped_column(SmallInteger)
    poss: Mapped[int | None] = mapped_column(Integer)
    poss_pct: Mapped[float | None] = mapped_column(Numeric(6, 3))
    ppp: Mapped[float | None] = mapped_column(Numeric(6, 3))
    pts: Mapped[int | None] = mapped_column(Integer)
    fgm: Mapped[int | None] = mapped_column(Integer)
    fga: Mapped[int | None] = mapped_column(Integer)
    fgmx: Mapped[int | None] = mapped_column(Integer)
    fg_pct: Mapped[float | None] = mapped_column(Numeric(6, 3))
    efg_pct: Mapped[float | None] = mapped_column(Numeric(6, 3))
    ft_poss_pct: Mapped[float | None] = mapped_column(Numeric(6, 3))
    tov_poss_pct: Mapped[float | None] = mapped_column(Numeric(6, 3))
    sf_poss_pct: Mapped[float | None] = mapped_column(Numeric(6, 3))
    plusone_poss_pct: Mapped[float | None] = mapped_column(Numeric(6, 3))
    score_poss_pct: Mapped[float | None] = mapped_column(Numeric(6, 3))
    percentile: Mapped[float | None] = mapped_column(Numeric(6, 3))


class DefensiveMatchup(ProvenanceMixin, Base):
    """Season totals for one offensive player guarded by one defender (NBA tracking)."""

    __tablename__ = "defensive_matchups"
    __table_args__ = (
        CheckConstraint(SEASON_TYPE_CHECK, name="season_type"),
        CheckConstraint("matchup_fgm <= matchup_fga", name="makes"),
        Index("ix_defensive_matchups_def", "season_id", "def_player_id"),
        quality_check(),
        {"schema": "stats"},
    )

    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True
    )
    season_type: Mapped[str] = mapped_column(Text, primary_key=True)
    off_player_id: Mapped[int] = mapped_column(
        ForeignKey("ref.players.player_id"), primary_key=True
    )
    def_player_id: Mapped[int] = mapped_column(
        ForeignKey("ref.players.player_id"), primary_key=True
    )
    gp: Mapped[int | None] = mapped_column(SmallInteger)
    matchup_sec: Mapped[float | None] = mapped_column(Numeric(9, 1))
    partial_poss: Mapped[float | None] = mapped_column(Numeric(8, 2))
    player_pts: Mapped[int | None] = mapped_column(Integer)
    team_pts: Mapped[int | None] = mapped_column(Integer)
    matchup_ast: Mapped[int | None] = mapped_column(Integer)
    matchup_tov: Mapped[int | None] = mapped_column(Integer)
    matchup_blk: Mapped[int | None] = mapped_column(Integer)
    matchup_fgm: Mapped[int | None] = mapped_column(Integer)
    matchup_fga: Mapped[int | None] = mapped_column(Integer)
    matchup_fg3m: Mapped[int | None] = mapped_column(Integer)
    matchup_fg3a: Mapped[int | None] = mapped_column(Integer)
    matchup_ftm: Mapped[int | None] = mapped_column(Integer)
    matchup_fta: Mapped[int | None] = mapped_column(Integer)
    help_blk: Mapped[int | None] = mapped_column(Integer)
    help_fgm: Mapped[int | None] = mapped_column(Integer)
    help_fga: Mapped[int | None] = mapped_column(Integer)
    sfl: Mapped[int | None] = mapped_column(Integer)
