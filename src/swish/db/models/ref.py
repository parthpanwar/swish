"""Reference entities: sources, seasons, franchises, teams, players and ID crosswalks."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import DATERANGE, JSONB, ExcludeConstraint, Range
from sqlalchemy.orm import Mapped, mapped_column

from swish.db.models.base import Base
from swish.db.models.mixins import ProvenanceMixin, quality_check


class Source(Base):
    __tablename__ = "sources"
    __table_args__ = {"schema": "ref"}

    source_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    source_key: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)
    homepage: Mapped[str | None] = mapped_column(Text)


class Season(Base):
    """``season_id`` is the starting year: 2025 means the 2025-26 season."""

    __tablename__ = "seasons"
    __table_args__ = {"schema": "ref"}

    season_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    label: Mapped[str] = mapped_column(Text, unique=True)
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    regular_season_games: Mapped[int | None] = mapped_column(SmallInteger)
    cba_version: Mapped[str | None] = mapped_column(Text)


class Franchise(Base):
    __tablename__ = "franchises"
    __table_args__ = {"schema": "ref"}

    franchise_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nba_team_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    canonical_name: Mapped[str] = mapped_column(Text)


class Team(ProvenanceMixin, Base):
    """One identity era of a franchise: the name and abbreviation it used over a run of seasons.

    ``valid_during`` runs from July 1 of the first season to July 1 after the last season
    (the league year boundary), so consecutive eras are adjacent and never overlap."""

    __tablename__ = "teams"
    __table_args__ = (
        ExcludeConstraint(
            ("franchise_id", "="), ("valid_during", "&&"), name="teams_no_overlap", using="gist"
        ),
        quality_check(),
        {"schema": "ref"},
    )

    team_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    franchise_id: Mapped[int] = mapped_column(ForeignKey("ref.franchises.franchise_id"))
    name: Mapped[str] = mapped_column(Text)  # full name as the league used it, e.g. "Brooklyn Nets"
    abbreviation: Mapped[str] = mapped_column(Text)
    first_season_id: Mapped[int] = mapped_column(SmallInteger)
    last_season_id: Mapped[int] = mapped_column(SmallInteger)
    valid_during: Mapped[Range[date]] = mapped_column(DATERANGE)


class Player(ProvenanceMixin, Base):
    __tablename__ = "players"
    __table_args__ = (
        Index("ix_players_name_normalized", "name_normalized"),
        quality_check(),
        {"schema": "ref"},
    )

    player_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(Text)
    name_normalized: Mapped[str] = mapped_column(Text)
    birth_date: Mapped[date | None] = mapped_column(Date)
    height_in: Mapped[float | None] = mapped_column(Numeric(4, 1))
    weight_lb: Mapped[int | None] = mapped_column(SmallInteger)
    draft_year: Mapped[int | None] = mapped_column(SmallInteger)
    draft_round: Mapped[int | None] = mapped_column(SmallInteger)
    draft_number: Mapped[int | None] = mapped_column(SmallInteger)
    from_year: Mapped[int | None] = mapped_column(SmallInteger)
    to_year: Mapped[int | None] = mapped_column(SmallInteger)


class PlayerIdMap(Base):
    __tablename__ = "player_id_map"
    __table_args__ = (
        # A provider's ID always refers to the same person, so the key is unique for all time.
        UniqueConstraint("provider", "provider_key", name="uq_player_id_map_key"),
        Index("ix_player_id_map_player", "player_id"),
        {"schema": "ref"},
    )

    map_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"))
    provider: Mapped[str] = mapped_column(Text)
    provider_key: Mapped[str] = mapped_column(Text)
    match_method: Mapped[str] = mapped_column(Text)
    match_confidence: Mapped[float] = mapped_column(Numeric(4, 3))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TeamIdMap(Base):
    __tablename__ = "team_id_map"
    __table_args__ = (
        UniqueConstraint("provider", "provider_key", "team_id", name="uq_team_id_map_key"),
        {"schema": "ref"},
    )

    map_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("ref.teams.team_id"))
    provider: Mapped[str] = mapped_column(Text)
    provider_key: Mapped[str] = mapped_column(Text)


class IdMatchQueue(Base):
    """Low-confidence identity matches awaiting manual review. Never auto-merged."""

    __tablename__ = "id_match_queue"
    __table_args__ = {"schema": "ref"}

    queue_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    provider: Mapped[str] = mapped_column(Text)
    provider_key: Mapped[str] = mapped_column(Text)
    candidate_player_id: Mapped[int | None] = mapped_column(ForeignKey("ref.players.player_id"))
    score: Mapped[float | None] = mapped_column(Numeric(4, 3))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(Text, server_default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MetricCatalog(Base):
    __tablename__ = "metric_catalog"
    __table_args__ = {"schema": "ref"}

    metric_key: Mapped[str] = mapped_column(Text, primary_key=True)
    family: Mapped[str] = mapped_column(Text)
    source_id: Mapped[int] = mapped_column(ForeignKey("ref.sources.source_id"))
    definition: Mapped[str | None] = mapped_column(Text)
    unit: Mapped[str | None] = mapped_column(Text)
    formula_ref: Mapped[str | None] = mapped_column(Text)


class MetricCoverage(Base):
    """Per-season observed coverage of each metric, written by the coverage probe."""

    __tablename__ = "metric_coverage"
    __table_args__ = {"schema": "ref"}

    metric_key: Mapped[str] = mapped_column(
        ForeignKey("ref.metric_catalog.metric_key"), primary_key=True
    )
    season_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    season_type: Mapped[str] = mapped_column(Text, primary_key=True)
    n_rows: Mapped[int] = mapped_column(Integer)
    n_nonnull: Mapped[int] = mapped_column(Integer)
    n_nonzero: Mapped[int | None] = mapped_column(Integer)  # non-null and non-zero/non-empty
    pct_nonnull: Mapped[float] = mapped_column(Numeric(6, 5))
    probed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ingestion_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("raw_meta.ingestion_runs.run_id")
    )


class TeamSeason(ProvenanceMixin, Base):
    """A franchise's conference and division in a season (NBA ``leaguestandingsv3``)."""

    __tablename__ = "team_seasons"
    __table_args__ = (
        CheckConstraint("conference IN ('East', 'West')", name="conference"),
        quality_check(),
        {"schema": "ref"},
    )

    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True
    )
    franchise_id: Mapped[int] = mapped_column(
        ForeignKey("ref.franchises.franchise_id"), primary_key=True
    )
    conference: Mapped[str] = mapped_column(Text)
    division: Mapped[str | None] = mapped_column(Text)
