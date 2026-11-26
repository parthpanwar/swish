"""Play-by-play events and the lineup stints derived from them (input to SWISH-RAPM).

Times: ``clock_sec`` is the game clock (seconds remaining in the period) as NBA Stats reports it;
``elapsed_sec`` is seconds since tip-off (12-minute quarters, 5-minute overtimes), which orders
events across periods and is what stints use.
"""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    Text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from swish.db.models.base import Base
from swish.db.models.mixins import ProvenanceMixin, quality_check


class PbpEvent(ProvenanceMixin, Base):
    """One NBA Stats ``playbyplayv3`` action. Values are stored as the source gives them;
    ``nba_person_id`` keeps the raw person id even when it does not resolve to a player
    (team and coach actions use 0 or a team id)."""

    __tablename__ = "pbp_events"
    __table_args__ = (
        Index("ix_pbp_events_player", "player_id"),
        quality_check(),
        {"schema": "stats"},
    )

    game_id: Mapped[str] = mapped_column(ForeignKey("stats.games.game_id"), primary_key=True)
    action_id: Mapped[int] = mapped_column(Integer, primary_key=True)  # unique within a game
    action_number: Mapped[int] = mapped_column(Integer)  # shared by linked actions (TOV + STL)
    period: Mapped[int] = mapped_column(SmallInteger)
    clock_sec: Mapped[float] = mapped_column(Numeric(5, 2))
    elapsed_sec: Mapped[float] = mapped_column(Numeric(7, 2))
    franchise_id: Mapped[int | None] = mapped_column(ForeignKey("ref.franchises.franchise_id"))
    nba_person_id: Mapped[int | None] = mapped_column(Integer)
    player_id: Mapped[int | None] = mapped_column(ForeignKey("ref.players.player_id"))
    location: Mapped[str | None] = mapped_column(Text)  # 'h' home, 'v' visitor
    action_type: Mapped[str | None] = mapped_column(Text)
    sub_type: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    is_field_goal: Mapped[bool] = mapped_column(Boolean)
    shot_result: Mapped[str | None] = mapped_column(Text)
    shot_value: Mapped[int | None] = mapped_column(SmallInteger)
    shot_distance: Mapped[int | None] = mapped_column(SmallInteger)
    x_legacy: Mapped[int | None] = mapped_column(SmallInteger)
    y_legacy: Mapped[int | None] = mapped_column(SmallInteger)
    score_home: Mapped[int | None] = mapped_column(SmallInteger)  # set only when the score changes
    score_away: Mapped[int | None] = mapped_column(SmallInteger)


class LineupStint(ProvenanceMixin, Base):
    """A stretch of game time with the same ten players on the floor, from one team's side.

    Each stint appears twice (once per team) with ``player_ids``/``opp_player_ids`` swapped.
    ``possessions`` is an **estimate** (Oliver: FGA - OREB + TOV + 0.44 x FTA, averaged over
    both teams), not an observed count. ``lineup_source`` says how the players on the floor at
    each period start were found: inferred from play-by-play, or from NBA Stats ``gamerotation``
    when inference failed."""

    __tablename__ = "lineup_stints"
    __table_args__ = (
        CheckConstraint("cardinality(player_ids) = 5", name="five_players"),
        CheckConstraint("cardinality(opp_player_ids) = 5", name="five_opponents"),
        CheckConstraint("end_sec >= start_sec", name="ordered"),
        CheckConstraint("lineup_source IN ('pbp', 'rotation')", name="lineup_source"),
        Index("ix_lineup_stints_players", "player_ids", postgresql_using="gin"),
        quality_check(),
        {"schema": "stats"},
    )

    game_id: Mapped[str] = mapped_column(ForeignKey("stats.games.game_id"), primary_key=True)
    franchise_id: Mapped[int] = mapped_column(
        ForeignKey("ref.franchises.franchise_id"), primary_key=True
    )
    stint_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    opp_franchise_id: Mapped[int] = mapped_column(ForeignKey("ref.franchises.franchise_id"))
    period: Mapped[int] = mapped_column(SmallInteger)
    start_sec: Mapped[float] = mapped_column(Numeric(7, 2))
    end_sec: Mapped[float] = mapped_column(Numeric(7, 2))
    player_ids: Mapped[list[int]] = mapped_column(ARRAY(Integer))
    opp_player_ids: Mapped[list[int]] = mapped_column(ARRAY(Integer))
    pts_for: Mapped[int] = mapped_column(SmallInteger)
    pts_against: Mapped[int] = mapped_column(SmallInteger)
    fga: Mapped[int] = mapped_column(SmallInteger)
    fta: Mapped[int] = mapped_column(SmallInteger)
    oreb: Mapped[int] = mapped_column(SmallInteger)
    tov: Mapped[int] = mapped_column(SmallInteger)
    opp_fga: Mapped[int] = mapped_column(SmallInteger)
    opp_fta: Mapped[int] = mapped_column(SmallInteger)
    opp_oreb: Mapped[int] = mapped_column(SmallInteger)
    opp_tov: Mapped[int] = mapped_column(SmallInteger)
    possessions: Mapped[float] = mapped_column(Numeric(6, 2))
    lineup_source: Mapped[str] = mapped_column(Text)
