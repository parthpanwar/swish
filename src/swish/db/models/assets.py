"""Roster and asset tables.

``roster_snapshots`` records who was on which team on the date it was fetched. Snapshots are
never overwritten, so the roster on any past fetch date can be reproduced; validity ranges
(``team_rosters``) can be derived from them later.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, SmallInteger, Text
from sqlalchemy.orm import Mapped, mapped_column

from swish.db.models.base import Base
from swish.db.models.mixins import ProvenanceMixin, quality_check

ROSTER_STATUSES = ("standard", "two_way")


class RosterSnapshot(ProvenanceMixin, Base):
    __tablename__ = "roster_snapshots"
    __table_args__ = (
        CheckConstraint("roster_status IN ('standard', 'two_way')", name="roster_status"),
        Index("ix_roster_snapshots_team", "as_of", "franchise_id"),
        quality_check(),
        {"schema": "assets"},
    )

    as_of: Mapped[date] = mapped_column(Date, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"), primary_key=True)
    season_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("ref.seasons.season_id"))
    franchise_id: Mapped[int] = mapped_column(ForeignKey("ref.franchises.franchise_id"))
    roster_status: Mapped[str] = mapped_column(Text)
    how_acquired: Mapped[str | None] = mapped_column(
        Text
    )  # NBA's text, e.g. "Traded from MIN on 07/10/26"
    jersey: Mapped[str | None] = mapped_column(Text)
