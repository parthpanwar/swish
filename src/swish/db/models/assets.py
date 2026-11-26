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


TRANSACTION_TYPES = ("trade", "signing", "waive", "conversion", "waiver_claim")


class Transaction(ProvenanceMixin, Base):
    """One NBA transaction (NBA.com player-movement feed). Trades group several movements under
    one ``source_key`` (NBA's GroupSort)."""

    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint(
            "transaction_type IN ('trade', 'signing', 'waive', 'conversion', 'waiver_claim')",
            name="transaction_type",
        ),
        Index("ix_transactions_date", "transaction_date"),
        quality_check(),
        {"schema": "assets"},
    )

    transaction_id: Mapped[int] = mapped_column(primary_key=True)
    source_key: Mapped[str] = mapped_column(Text, unique=True)
    transaction_date: Mapped[date] = mapped_column(Date)
    transaction_type: Mapped[str] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text)


class TransactionAsset(ProvenanceMixin, Base):
    """One movement within a transaction, as NBA.com describes it. ``asset_type`` 'player' has
    a player; 'consideration' is NBA's "draft/cash consideration" text with no pick details
    (those come from the curated pick ledger)."""

    __tablename__ = "transaction_assets"
    __table_args__ = (
        CheckConstraint("asset_type IN ('player', 'consideration')", name="asset_type"),
        Index("ix_transaction_assets_player", "player_id"),
        quality_check(),
        {"schema": "assets"},
    )

    transaction_id: Mapped[int] = mapped_column(
        ForeignKey("assets.transactions.transaction_id"), primary_key=True
    )
    seq: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    to_franchise_id: Mapped[int | None] = mapped_column(ForeignKey("ref.franchises.franchise_id"))
    from_franchise_id: Mapped[int | None] = mapped_column(ForeignKey("ref.franchises.franchise_id"))
    asset_type: Mapped[str] = mapped_column(Text)
    nba_person_id: Mapped[int | None] = mapped_column()
    player_id: Mapped[int | None] = mapped_column(ForeignKey("ref.players.player_id"))
    description: Mapped[str] = mapped_column(Text)
