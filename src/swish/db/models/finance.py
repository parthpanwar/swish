"""Salary-cap parameters and contracts.

Every CBA figure is a row in ``cba_parameters`` with its own source URL, so no number in the cap
engine is uncited. ``finance.cba_seasons`` is a view that pivots them into one row per season.
Contracts come from the curated ledger (``data/curated/contracts/``), one row per contract-season,
each with a citation.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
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
from sqlalchemy.orm import Mapped, mapped_column

from swish.db.models.base import Base
from swish.db.models.mixins import ProvenanceMixin, quality_check

CBA_PARAMETERS = (
    "salary_cap",
    "tax_level",
    "first_apron",
    "second_apron",
    "minimum_team_salary",
    "non_taxpayer_mle",
    "taxpayer_mle",
    "room_mle",
    "bi_annual_exception",
)
SOURCE_KINDS = ("official", "secondary")
CONTRACT_TYPES = (
    "rookie_scale", "veteran", "minimum", "two_way", "ten_day", "extension", "rfa_offer_sheet",
    "exhibit_10", "other",
)  # fmt: skip
SIGNED_VIA = (
    "bird", "early_bird", "non_bird", "non_taxpayer_mle", "taxpayer_mle", "room_mle",
    "bi_annual", "cap_room", "minimum", "rookie_scale", "two_way", "unknown",
)  # fmt: skip
# "player_or_team": a reported "double/mutual" option where either side can trigger the year
# (e.g. Ellis and Wagner, 2026). Reports note the league may not permit it; kept as reported.
# "unknown": the option terms for that season were not reported (distinct from "none").
OPTION_TYPES = ("none", "unknown", "player", "team", "early_termination", "player_or_team")
OPTION_DECISIONS = ("exercised", "declined", "pending")
SALARY_PRECISION = ("exact", "rounded")  # "rounded": reported like "$9MM"


def _in(col: str, values: tuple[str, ...]) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in values)})"


class CbaParameter(Base):
    __tablename__ = "cba_parameters"
    __table_args__ = (
        CheckConstraint(_in("parameter", CBA_PARAMETERS), name="parameter"),
        CheckConstraint(_in("source_kind", SOURCE_KINDS), name="source_kind"),
        CheckConstraint("value_usd > 0", name="positive"),
        {"schema": "finance"},
    )

    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True
    )
    parameter: Mapped[str] = mapped_column(Text, primary_key=True)
    value_usd: Mapped[int] = mapped_column(BigInteger)
    cba_version: Mapped[str] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text)
    source_kind: Mapped[str] = mapped_column(Text)
    verified_on: Mapped[date] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)


class PlayerContract(ProvenanceMixin, Base):
    __tablename__ = "player_contracts"
    __table_args__ = (
        CheckConstraint(_in("contract_type", CONTRACT_TYPES), name="contract_type"),
        CheckConstraint(_in("signed_via", SIGNED_VIA), name="signed_via"),
        Index("ix_player_contracts_player", "player_id"),
        quality_check(),
        {"schema": "finance"},
    )

    contract_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    contract_key: Mapped[str] = mapped_column(Text, unique=True)  # stable key from the ledger
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"))
    signing_franchise_id: Mapped[int] = mapped_column(ForeignKey("ref.franchises.franchise_id"))
    signed_date: Mapped[date | None] = mapped_column(Date)  # NULL when not reported
    contract_type: Mapped[str] = mapped_column(Text)
    signed_via: Mapped[str] = mapped_column(Text)
    trade_eligible_date: Mapped[date | None] = mapped_column(Date)
    # Reported headline value, e.g. "two years, $18 million". Often rounded.
    reported_total_value: Mapped[int | None] = mapped_column(BigInteger)
    # False when the contract's full length has not been reported (e.g. two-way deals).
    term_known: Mapped[bool] = mapped_column(Boolean, server_default="true")
    # When this contract became known (for point-in-time backtests). Defaults to signed_date;
    # NULL when neither is known, and such contracts are excluded from backtests.
    recorded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_url: Mapped[str] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)


class ContractYear(Base):
    __tablename__ = "contract_years"
    __table_args__ = (
        UniqueConstraint("contract_id", "season_id", name="uq_contract_years_season"),
        CheckConstraint(_in("option_type", OPTION_TYPES), name="option_type"),
        CheckConstraint(
            f"option_decision IS NULL OR {_in('option_decision', OPTION_DECISIONS)}",
            name="option_decision",
        ),
        CheckConstraint(
            "(base_salary IS NULL) = (salary_precision IS NULL)", name="precision_with_salary"
        ),
        CheckConstraint(
            f"salary_precision IS NULL OR {_in('salary_precision', SALARY_PRECISION)}",
            name="salary_precision",
        ),
        CheckConstraint("cap_hit >= 0 AND base_salary >= 0", name="non_negative"),
        CheckConstraint(
            "guaranteed_amount IS NULL "
            "OR (guaranteed_amount >= 0 AND guaranteed_amount <= base_salary)",
            name="guarantee_within_salary",
        ),
        {"schema": "finance"},
    )

    contract_year_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    contract_id: Mapped[int] = mapped_column(
        ForeignKey("finance.player_contracts.contract_id", ondelete="CASCADE")
    )
    season_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("ref.seasons.season_id"))
    # NULL = not publicly reported. Never estimated in the ledger.
    base_salary: Mapped[int | None] = mapped_column(BigInteger)
    salary_precision: Mapped[str | None] = mapped_column(Text)
    cap_hit: Mapped[int | None] = mapped_column(BigInteger)
    guaranteed_amount: Mapped[int | None] = mapped_column(BigInteger)  # NULL = not known
    guarantee_date: Mapped[date | None] = mapped_column(Date)
    option_type: Mapped[str] = mapped_column(Text, server_default="none")
    option_decision: Mapped[str | None] = mapped_column(Text)
    likely_bonus: Mapped[int | None] = mapped_column(BigInteger)
    unlikely_bonus: Mapped[int | None] = mapped_column(BigInteger)
    trade_kicker_pct: Mapped[float | None] = mapped_column(Numeric(5, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RookieScale(Base):
    """First-round rookie scale salary by draft year, pick and contract year (1-4)."""

    __tablename__ = "rookie_scale"
    __table_args__ = (
        CheckConstraint("pick BETWEEN 1 AND 30", name="pick"),
        CheckConstraint("contract_year BETWEEN 1 AND 4", name="contract_year"),
        {"schema": "finance"},
    )

    draft_year: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    pick: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    contract_year: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    season_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("ref.seasons.season_id"))
    salary_120pct: Mapped[int] = mapped_column(BigInteger)
    source_url: Mapped[str] = mapped_column(Text)


class MinimumScale(Base):
    """Minimum annual salary by season and years of service (0 to 10+)."""

    __tablename__ = "minimum_scale"
    __table_args__ = (
        CheckConstraint("years_of_service BETWEEN 0 AND 10", name="years_of_service"),
        CheckConstraint("salary_usd > 0", name="positive_salary"),
        {"schema": "finance"},
    )

    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), primary_key=True
    )
    years_of_service: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    salary_usd: Mapped[int] = mapped_column(BigInteger)
    source_url: Mapped[str] = mapped_column(Text)


ESTIMATE_METHODS = (
    "observed_exact",
    "observed_rounded",
    "rookie_scale",
    "reported_total_split",
    "two_way_excluded",
    "max_salary",
    "minimum_scale",
    "incentive_split",
)


class SalaryEstimate(Base):
    """The ASSUMPTION LAYER: best available cap-hit figure for each contract-season.

    Rebuilt from the ledger by ``swish estimates build``; never written back to the ledger.
    ``method`` says how the figure was produced, and observed values carry no uncertainty
    except rounding. Contract-seasons with no defensible estimate have no row at all.
    """

    __tablename__ = "salary_estimates"
    __table_args__ = (
        CheckConstraint(_in("method", ESTIMATE_METHODS), name="method"),
        CheckConstraint("low_usd <= estimate_usd AND estimate_usd <= high_usd", name="ordered"),
        {"schema": "finance"},
    )

    contract_year_id: Mapped[int] = mapped_column(
        ForeignKey("finance.contract_years.contract_year_id", ondelete="CASCADE"),
        primary_key=True,
    )
    method: Mapped[str] = mapped_column(Text)
    estimate_usd: Mapped[int] = mapped_column(BigInteger)
    low_usd: Mapped[int] = mapped_column(BigInteger)
    high_usd: Mapped[int] = mapped_column(BigInteger)
    basis: Mapped[str] = mapped_column(Text)  # one-line, human-readable explanation
    assumption_version: Mapped[str] = mapped_column(Text)
    built_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


DEAD_MONEY_KINDS = ("waived_guaranteed", "stretched", "buyout", "other")


class DeadMoney(Base, ProvenanceMixin):
    """Dead money allocated against team payroll.

    Includes waived guaranteed contracts and stretch provision amounts.
    Each record specifies franchise, season, player, amount in USD, and cited source URL.
    """

    __tablename__ = "dead_money"
    __table_args__ = (
        CheckConstraint(_in("dead_money_kind", DEAD_MONEY_KINDS), name="dead_money_kind"),
        CheckConstraint("amount_usd >= 0", name="non_negative_amount"),
        Index("ix_dead_money_franchise_season", "franchise_id", "season_id"),
        {"schema": "finance"},
    )

    dead_money_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    franchise_id: Mapped[int] = mapped_column(
        ForeignKey("ref.franchises.franchise_id"), nullable=False
    )
    player_id: Mapped[int] = mapped_column(ForeignKey("ref.players.player_id"), nullable=False)
    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), nullable=False
    )
    dead_money_kind: Mapped[str] = mapped_column(Text, nullable=False)
    amount_usd: Mapped[int] = mapped_column(BigInteger, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)


CAP_HOLD_KINDS = (
    "free_agent",
    "first_round_pick",
    "qualifying_offer",
    "two_way",
    "exception",
    "incomplete_roster",
    "other",
)


class CapHold(Base, ProvenanceMixin):
    """Cap holds on team salary before rights are renounced or signed.

    Covers free agent holds, draft pick holds, qualifying offers, and exceptions.
    """

    __tablename__ = "cap_holds"
    __table_args__ = (
        CheckConstraint(_in("hold_kind", CAP_HOLD_KINDS), name="hold_kind"),
        CheckConstraint("amount_usd >= 0", name="non_negative_hold_amount"),
        Index("ix_cap_holds_franchise_season", "franchise_id", "season_id"),
        {"schema": "finance"},
    )

    hold_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    franchise_id: Mapped[int] = mapped_column(
        ForeignKey("ref.franchises.franchise_id"), nullable=False
    )
    player_id: Mapped[int | None] = mapped_column(ForeignKey("ref.players.player_id"))
    season_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ref.seasons.season_id"), nullable=False
    )
    hold_kind: Mapped[str] = mapped_column(Text, nullable=False)
    amount_usd: Mapped[int] = mapped_column(BigInteger, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
