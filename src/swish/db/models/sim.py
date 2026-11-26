"""Simulation runs (docs/05 §5.8). Every number here is **simulated**, and labelled as such
in the API and UI."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, SmallInteger, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from swish.db.models.base import Base


class SeasonRun(Base):
    __tablename__ = "season_runs"
    __table_args__ = ({"schema": "sim"},)

    run_id: Mapped[int] = mapped_column(primary_key=True)
    season_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("ref.seasons.season_id"))
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    iterations: Mapped[int] = mapped_column(Integer)
    seed: Mapped[int] = mapped_column(Integer)
    rapm_model_id: Mapped[int] = mapped_column(ForeignKey("ml.models.model_id"))
    lottery_rules: Mapped[str] = mapped_column(Text)
    notes: Mapped[list[str]] = mapped_column(JSONB)
    code_version: Mapped[str | None] = mapped_column(Text)


class TeamOutcome(Base):
    __tablename__ = "team_outcomes"
    __table_args__ = ({"schema": "sim"},)

    run_id: Mapped[int] = mapped_column(ForeignKey("sim.season_runs.run_id"), primary_key=True)
    franchise_id: Mapped[int] = mapped_column(
        ForeignKey("ref.franchises.franchise_id"), primary_key=True
    )
    strength_mean: Mapped[float] = mapped_column(Numeric(6, 2))
    strength_sd: Mapped[float] = mapped_column(Numeric(6, 2))
    wins_mean: Mapped[float] = mapped_column(Numeric(5, 1))
    wins_p10: Mapped[float] = mapped_column(Numeric(5, 1))
    wins_p90: Mapped[float] = mapped_column(Numeric(5, 1))
    p_playoffs: Mapped[float] = mapped_column(Numeric(5, 4))
    p_finals: Mapped[float] = mapped_column(Numeric(5, 4))
    p_title: Mapped[float] = mapped_column(Numeric(5, 4))
    # P(own first-round pick lands at slot k), k = 1..30
    pick_dist: Mapped[list[float]] = mapped_column(JSONB)
    # expected 4-season PAR of the pick (value-by-slot curve), and its p10/p90 over slots
    pick_value: Mapped[dict[str, Any]] = mapped_column(JSONB)
