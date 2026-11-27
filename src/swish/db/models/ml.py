"""Feature sets and model outputs (docs/03-database-schema.md §3.4, docs/05).

``features`` holds versioned, point-in-time player-season features. ``ml`` holds model runs
(``models``: parameters, seed, feature-set version, code version, metrics; this stands in for
MLflow, see docs/models/README) and their outputs. Archetype labels are written by a person (or
proposed for review) from centroid profiles; they are never model inputs.
"""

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
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from swish.db.models.base import Base


class FeatureSet(Base):
    __tablename__ = "feature_sets"
    __table_args__ = ({"schema": "features"},)

    version: Mapped[str] = mapped_column(Text, primary_key=True)  # e.g. "player_season_v1"
    description: Mapped[str] = mapped_column(Text)
    spec: Mapped[dict[str, Any]] = mapped_column(JSONB)  # feature -> group, tier, definition
    params: Mapped[dict[str, Any]] = mapped_column(JSONB)  # fitted priors, population rule
    code_version: Mapped[str] = mapped_column(Text)
    built_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PlayerSeasonFeatures(Base):
    """One row per player-season (regular season). ``raw`` holds the rate/share values (with
    shrunk percentages), ``z`` the within-season z-scores against qualified players. Features
    missing for a season (e.g. tracking before 2013-14) are absent, never zero."""

    __tablename__ = "player_season_features"
    __table_args__ = (
        CheckConstraint("tier IN ('box', 'full')", name="tier"),
        Index("ix_player_season_features_season", "feature_set_version", "season_id"),
        {"schema": "features"},
    )

    feature_set_version: Mapped[str] = mapped_column(
        ForeignKey("features.feature_sets.version"), primary_key=True
    )
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"), primary_key=True)
    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True
    )
    as_of_date: Mapped[date] = mapped_column(Date)  # data through this date (season end or today)
    tier: Mapped[str] = mapped_column(Text)
    qualified: Mapped[bool] = mapped_column()  # meets the population rule (>= 500 minutes)
    minutes: Mapped[float] = mapped_column(Numeric(7, 1))
    possessions: Mapped[float | None] = mapped_column(Numeric(7, 1))
    age: Mapped[float | None] = mapped_column(Numeric(4, 1))
    raw: Mapped[dict[str, float]] = mapped_column(JSONB)
    z: Mapped[dict[str, float]] = mapped_column(JSONB)


class Model(Base):
    __tablename__ = "models"
    __table_args__ = (
        CheckConstraint("status IN ('candidate', 'production', 'retired')", name="status"),
        {"schema": "ml"},
    )

    model_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text)  # e.g. "archetypes"
    version: Mapped[str] = mapped_column(Text)
    feature_set_version: Mapped[str] = mapped_column(ForeignKey("features.feature_sets.version"))
    trained_through_season: Mapped[int] = mapped_column(SmallInteger)
    seed: Mapped[int] = mapped_column(Integer)
    params: Mapped[dict[str, Any]] = mapped_column(JSONB)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONB)
    code_version: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, server_default="candidate")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ArchetypeDefinition(Base):
    __tablename__ = "archetype_definitions"
    __table_args__ = (
        CheckConstraint("label_status IN ('proposed', 'approved')", name="label_status"),
        {"schema": "ml"},
    )

    model_id: Mapped[int] = mapped_column(ForeignKey("ml.models.model_id"), primary_key=True)
    archetype_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    label: Mapped[str | None] = mapped_column(Text)
    label_status: Mapped[str] = mapped_column(Text, server_default="proposed")
    justification: Mapped[str | None] = mapped_column(Text)  # why the label fits the profile
    size: Mapped[int] = mapped_column(Integer)  # training player-seasons with this as main
    centroid: Mapped[dict[str, float]] = mapped_column(JSONB)  # mean feature z-scores
    exemplars: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)  # nearest real player-seasons


class PlayerArchetype(Base):
    """Soft memberships: one row per archetype with probability > 0.05."""

    __tablename__ = "player_archetypes"
    __table_args__ = (
        CheckConstraint("membership_prob > 0 AND membership_prob <= 1", name="prob"),
        Index("ix_player_archetypes_player", "player_id", "season_id"),
        {"schema": "ml"},
    )

    model_id: Mapped[int] = mapped_column(ForeignKey("ml.models.model_id"), primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"), primary_key=True)
    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True
    )
    archetype_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    membership_prob: Mapped[float] = mapped_column(Numeric(5, 4))


class PlayerRating(Base):
    """Impact ratings (SWISH-RAPM and its baselines) for the window ending in ``season_id``.
    ``o`` = points added per 100 possessions on offence, ``d`` = points prevented per 100 on
    defence (positive = good), ``net`` = o + d. Standard errors from the Bayesian-ridge reading.
    Window ratings use only seasons <= ``season_id`` (point-in-time)."""

    __tablename__ = "player_ratings"
    __table_args__ = (
        Index("ix_player_ratings_season", "model_id", "season_id"),
        {"schema": "ml"},
    )

    model_id: Mapped[int] = mapped_column(ForeignKey("ml.models.model_id"), primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"), primary_key=True)
    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True
    )
    o: Mapped[float] = mapped_column(Numeric(6, 3))
    d: Mapped[float] = mapped_column(Numeric(6, 3))
    net: Mapped[float] = mapped_column(Numeric(6, 3))
    se_o: Mapped[float | None] = mapped_column(Numeric(6, 3))
    se_d: Mapped[float | None] = mapped_column(Numeric(6, 3))
    possessions: Mapped[float] = mapped_column(Numeric(8, 1))  # in that season's stints


class PlayerSimilarity(Base):
    """Nearest player-seasons in the weighted feature space (docs/05 §5.4), excluding the same
    player. ``explanation``: squared-distance share by feature group plus the three most alike
    and three most different features as signed z-score gaps (neighbour minus player)."""

    __tablename__ = "player_similarity"
    __table_args__ = (
        Index("ix_player_similarity_query", "model_id", "player_id", "season_id"),
        {"schema": "ml"},
    )

    model_id: Mapped[int] = mapped_column(ForeignKey("ml.models.model_id"), primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"), primary_key=True)
    season_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    rank: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    neighbor_player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"))
    neighbor_season_id: Mapped[int] = mapped_column(SmallInteger)
    distance: Mapped[float] = mapped_column(Numeric(7, 4))
    explanation: Mapped[dict[str, Any]] = mapped_column(JSONB)


class PlayerUndervaluation(Base):
    """Basketball undervaluation (docs/05 §5.7): impact value vs a conventional-stats estimate.
    ``drivers``: the three largest per-feature contributions to the conventional estimate."""

    __tablename__ = "player_undervaluation"
    __table_args__ = ({"schema": "ml"},)

    model_id: Mapped[int] = mapped_column(ForeignKey("ml.models.model_id"), primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"), primary_key=True)
    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True
    )
    value: Mapped[float] = mapped_column(Numeric(7, 2))  # impact points added (RAPM x poss)
    conventional: Mapped[float] = mapped_column(Numeric(7, 2))
    undervaluation: Mapped[float] = mapped_column(Numeric(7, 2))
    percentile: Mapped[float] = mapped_column(Numeric(5, 4))  # within the season
    drivers: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)


class ContractSurplus(Base):
    """Contract surplus per contract season (docs/05 §5.6.3): market value of expected points
    above replacement minus the salary estimate. ``surplus_low``/``surplus_high`` carry the
    salary estimate's range (market-value uncertainty isn't in them yet)."""

    __tablename__ = "contract_surplus"
    __table_args__ = ({"schema": "ml"},)

    model_id: Mapped[int] = mapped_column(ForeignKey("ml.models.model_id"), primary_key=True)
    # derived from the ledger: a ledger reload deletes these rows (rerun `swish ml surplus`)
    contract_id: Mapped[int] = mapped_column(
        ForeignKey("finance.player_contracts.contract_id", ondelete="CASCADE"), primary_key=True
    )
    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True
    )
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"))
    par: Mapped[float] = mapped_column(Numeric(7, 1))
    market_value_usd: Mapped[int] = mapped_column(BigInteger)
    salary_usd: Mapped[int] = mapped_column(BigInteger)
    surplus_usd: Mapped[int] = mapped_column(BigInteger)
    surplus_low_usd: Mapped[int] = mapped_column(BigInteger)
    surplus_high_usd: Mapped[int] = mapped_column(BigInteger)
