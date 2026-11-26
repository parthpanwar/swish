"""Game and season statistics. Team references use ``franchise_id`` (the NBA ``TEAM_ID``, which
follows a franchise through relocations); the era name for a date comes from ``ref.teams``."""

from __future__ import annotations

from datetime import date

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from swish.db.models.base import Base
from swish.db.models.mixins import ProvenanceMixin, quality_check

# Play-in games (from 2020-21) are their own season type, as NBA Stats lists them.
SEASON_TYPE_CHECK = "season_type IN ('regular', 'playoffs', 'playin')"


class BoxMixin:
    """Counting stats shared by game logs and season totals. Percentages are not stored; they
    are derived from makes and attempts so they can never disagree with them."""

    min: Mapped[float | None] = mapped_column(Numeric(7, 2))
    fgm: Mapped[int | None] = mapped_column(Integer)
    fga: Mapped[int | None] = mapped_column(Integer)
    fg3m: Mapped[int | None] = mapped_column(Integer)
    fg3a: Mapped[int | None] = mapped_column(Integer)
    ftm: Mapped[int | None] = mapped_column(Integer)
    fta: Mapped[int | None] = mapped_column(Integer)
    oreb: Mapped[int | None] = mapped_column(Integer)
    dreb: Mapped[int | None] = mapped_column(Integer)
    reb: Mapped[int | None] = mapped_column(Integer)
    ast: Mapped[int | None] = mapped_column(Integer)
    stl: Mapped[int | None] = mapped_column(Integer)
    blk: Mapped[int | None] = mapped_column(Integer)
    tov: Mapped[int | None] = mapped_column(Integer)
    pf: Mapped[int | None] = mapped_column(Integer)
    pts: Mapped[int | None] = mapped_column(Integer)
    plus_minus: Mapped[float | None] = mapped_column(Numeric(7, 1))


BOX_COLUMNS = (
    "min", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "oreb", "dreb", "reb",
    "ast", "stl", "blk", "tov", "pf", "pts", "plus_minus",
)  # fmt: skip


def box_checks(prefix: str) -> list[CheckConstraint]:
    return [
        CheckConstraint("fgm <= fga AND fg3m <= fg3a AND ftm <= fta", name=f"{prefix}_makes"),
        CheckConstraint("fg3m <= fgm AND fg3a <= fga", name=f"{prefix}_threes"),
        CheckConstraint("min >= 0", name=f"{prefix}_min"),
    ]


class Game(ProvenanceMixin, Base):
    __tablename__ = "games"
    __table_args__ = (
        CheckConstraint(SEASON_TYPE_CHECK, name="season_type"),
        CheckConstraint("home_franchise_id <> away_franchise_id", name="distinct_teams"),
        # Neutral-site games (international games, NBA Cup knockouts in Las Vegas) are listed
        # with both teams as visitors, so the source does not say which side was "home".
        CheckConstraint(
            "is_neutral_site OR (home_franchise_id IS NOT NULL AND away_franchise_id IS NOT NULL)",
            name="home_known_unless_neutral",
        ),
        Index("ix_games_date", "game_date"),
        quality_check(),
        {"schema": "stats"},
    )

    game_id: Mapped[str] = mapped_column(Text, primary_key=True)  # NBA game id
    season_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("ref.seasons.season_id"))
    season_type: Mapped[str] = mapped_column(Text)
    game_date: Mapped[date] = mapped_column(Date)
    is_neutral_site: Mapped[bool] = mapped_column(Boolean, server_default="false")
    # False for scheduled games that were never played but still appear in the logs with no
    # result and 0 minutes (e.g. BOS-IND on 2013-04-16, cancelled after the Boston Marathon
    # bombing).
    was_played: Mapped[bool] = mapped_column(Boolean, server_default="true")
    home_franchise_id: Mapped[int | None] = mapped_column(ForeignKey("ref.franchises.franchise_id"))
    away_franchise_id: Mapped[int | None] = mapped_column(ForeignKey("ref.franchises.franchise_id"))
    home_pts: Mapped[int | None] = mapped_column(Integer)
    away_pts: Mapped[int | None] = mapped_column(Integer)


class TeamGameLog(BoxMixin, ProvenanceMixin, Base):
    __tablename__ = "team_game_logs"

    @declared_attr.directive
    def __table_args__(cls) -> tuple[object, ...]:
        return (*box_checks("tgl"), quality_check(), {"schema": "stats"})

    game_id: Mapped[str] = mapped_column(ForeignKey("stats.games.game_id"), primary_key=True)
    franchise_id: Mapped[int] = mapped_column(
        ForeignKey("ref.franchises.franchise_id"), primary_key=True
    )
    is_home: Mapped[bool] = mapped_column(Boolean)
    won: Mapped[bool | None] = mapped_column(Boolean)


class PlayerGameLog(BoxMixin, ProvenanceMixin, Base):
    __tablename__ = "player_game_logs"

    @declared_attr.directive
    def __table_args__(cls) -> tuple[object, ...]:
        return (
            *box_checks("pgl"),
            Index("ix_player_game_logs_player", "player_id"),
            quality_check(),
            {"schema": "stats"},
        )

    game_id: Mapped[str] = mapped_column(ForeignKey("stats.games.game_id"), primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"), primary_key=True)
    franchise_id: Mapped[int] = mapped_column(ForeignKey("ref.franchises.franchise_id"))


class PlayerSeasonStats(BoxMixin, ProvenanceMixin, Base):
    """One row per player-season-type for all teams combined (``franchise_id`` NULL, from NBA
    Stats), plus one row per team the player appeared for (derived from game logs)."""

    __tablename__ = "player_season_stats"

    @declared_attr.directive
    def __table_args__(cls) -> tuple[object, ...]:
        return (
            CheckConstraint(SEASON_TYPE_CHECK, name="season_type"),
            *box_checks("pss"),
            Index(
                "uq_player_season_stats_scope",
                "player_id",
                "season_id",
                "season_type",
                text("COALESCE(franchise_id, 0)"),
                unique=True,
            ),
            Index("ix_player_season_stats_season", "season_id", "player_id"),
            quality_check(),
            {"schema": "stats"},
        )

    stat_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"))
    season_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("ref.seasons.season_id"))
    season_type: Mapped[str] = mapped_column(Text)
    franchise_id: Mapped[int | None] = mapped_column(ForeignKey("ref.franchises.franchise_id"))
    is_multi_team_total: Mapped[bool] = mapped_column(Boolean)
    age: Mapped[float | None] = mapped_column(Numeric(4, 1))
    gp: Mapped[int | None] = mapped_column(SmallInteger)
    w: Mapped[int | None] = mapped_column(SmallInteger)
    l: Mapped[int | None] = mapped_column(SmallInteger)  # noqa: E741
    blka: Mapped[int | None] = mapped_column(Integer)
    pfd: Mapped[int | None] = mapped_column(Integer)
    dd2: Mapped[int | None] = mapped_column(SmallInteger)
    td3: Mapped[int | None] = mapped_column(SmallInteger)


ADVANCED_COLUMNS = (
    "off_rating", "def_rating", "net_rating", "e_off_rating", "e_def_rating", "e_net_rating",
    "ast_pct", "ast_to", "ast_ratio", "oreb_pct", "dreb_pct", "reb_pct", "tm_tov_pct",
    "efg_pct", "ts_pct", "usg_pct", "pace", "pie", "poss",
)  # fmt: skip


class PlayerAdvancedMetrics(ProvenanceMixin, Base):
    """NBA Stats 'Advanced' measure type, all teams combined. These are NBA's own estimates,
    stored as observed values from the source, not SWISH model outputs."""

    __tablename__ = "player_advanced_metrics"
    __table_args__ = (
        CheckConstraint(SEASON_TYPE_CHECK, name="season_type"),
        quality_check(),
        {"schema": "stats"},
    )

    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"), primary_key=True)
    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True
    )
    season_type: Mapped[str] = mapped_column(Text, primary_key=True)
    off_rating: Mapped[float | None] = mapped_column(Numeric(6, 1))
    def_rating: Mapped[float | None] = mapped_column(Numeric(6, 1))
    net_rating: Mapped[float | None] = mapped_column(Numeric(6, 1))
    e_off_rating: Mapped[float | None] = mapped_column(Numeric(6, 1))
    e_def_rating: Mapped[float | None] = mapped_column(Numeric(6, 1))
    e_net_rating: Mapped[float | None] = mapped_column(Numeric(6, 1))
    ast_pct: Mapped[float | None] = mapped_column(Numeric(5, 3))
    ast_to: Mapped[float | None] = mapped_column(Numeric(6, 2))
    ast_ratio: Mapped[float | None] = mapped_column(Numeric(5, 1))
    oreb_pct: Mapped[float | None] = mapped_column(Numeric(5, 3))
    dreb_pct: Mapped[float | None] = mapped_column(Numeric(5, 3))
    reb_pct: Mapped[float | None] = mapped_column(Numeric(5, 3))
    tm_tov_pct: Mapped[float | None] = mapped_column(Numeric(5, 1))
    efg_pct: Mapped[float | None] = mapped_column(Numeric(5, 3))
    ts_pct: Mapped[float | None] = mapped_column(Numeric(5, 3))
    usg_pct: Mapped[float | None] = mapped_column(Numeric(5, 3))
    pace: Mapped[float | None] = mapped_column(Numeric(6, 2))
    pie: Mapped[float | None] = mapped_column(Numeric(5, 3))
    poss: Mapped[int | None] = mapped_column(Integer)
