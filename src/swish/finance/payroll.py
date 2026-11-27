"""Team payroll for a season from the latest roster snapshot, the ledger and the assumption
layer. Every line says whether its figure is observed, assumed or missing.

Not included (not yet modelled): dead money from waived or stretched players, cap holds,
incentive bonuses, and exceptions. Payroll here is the sum over the current roster only.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import text
from sqlalchemy.orm import Session

OBSERVED = ("observed_exact", "observed_rounded")


@dataclass
class PayrollLine:
    player: str
    roster_status: str
    contract_key: str | None
    method: str | None
    estimate: int | None
    low: int | None
    high: int | None
    basis: str | None
    player_id: int | None = None
    source_url: str | None = None  # the cited page behind the contract, if any


@dataclass
class DeadMoneyLine:
    player: str
    kind: str
    amount: int
    notes: str | None
    source_url: str | None = None


@dataclass
class CapHoldLine:
    player: str | None
    kind: str
    amount: int
    notes: str | None


@dataclass
class Payroll:
    team: str
    season_id: int
    as_of: str
    lines: list[PayrollLine] = field(default_factory=list)
    thresholds: dict[str, int] = field(default_factory=dict)
    dead_money_lines: list[DeadMoneyLine] = field(default_factory=list)
    cap_hold_lines: list[CapHoldLine] = field(default_factory=list)

    @property
    def counted(self) -> list[PayrollLine]:
        return [line for line in self.lines if line.estimate is not None]

    @property
    def missing(self) -> list[PayrollLine]:
        return [line for line in self.lines if line.estimate is None]

    @property
    def dead_money_total(self) -> int:
        return sum(dm.amount for dm in self.dead_money_lines)

    @property
    def cap_holds_total(self) -> int:
        return sum(ch.amount for ch in self.cap_hold_lines)

    def total(self, which: str = "estimate") -> int:
        return sum(getattr(line, which) or 0 for line in self.counted) + self.dead_money_total

    @property
    def observed_total(self) -> int:
        return sum(line.estimate or 0 for line in self.counted if line.method in OBSERVED)
        return sum(line.estimate or 0 for line in self.counted if line.method in OBSERVED)


def team_payroll(session: Session, team: str, season_id: int) -> Payroll:
    """``team`` is an abbreviation (BKN) or part of the franchise name."""
    # Exact abbreviation first; a name search would let "DEN" match "Golden State".
    franchise = session.execute(
        text(
            "SELECT DISTINCT f.franchise_id, f.canonical_name FROM ref.franchises f "
            "JOIN ref.teams t ON t.franchise_id = f.franchise_id WHERE t.abbreviation = upper(:q)"
        ),
        {"q": team},
    ).all()
    if not franchise:
        franchise = session.execute(
            text(
                "SELECT franchise_id, canonical_name FROM ref.franchises "
                "WHERE canonical_name ILIKE '%' || :q || '%'"
            ),
            {"q": team},
        ).all()
    if len(franchise) != 1:
        raise LookupError(f"team {team!r} matched {len(franchise)} franchises")
    franchise_id, name = franchise[0]
    as_of = session.execute(
        text(
            "SELECT max(as_of) FROM assets.roster_snapshots "
            "WHERE franchise_id = :f AND season_id = :s"
        ),
        {"f": franchise_id, "s": season_id},
    ).scalar_one()
    if as_of is None:
        raise LookupError(f"no roster snapshot for {name} in season {season_id}")
    rows = session.execute(
        text(
            """
            SELECT p.full_name, r.roster_status, c.contract_key, e.method, e.estimate_usd,
                   e.low_usd, e.high_usd, e.basis, p.player_id, c.source_url
            FROM assets.roster_snapshots r
            JOIN ref.players p USING (player_id)
            LEFT JOIN LATERAL (
                SELECT c.contract_key, c.source_url, y.contract_year_id
                FROM finance.player_contracts c
                JOIN finance.contract_years y USING (contract_id)
                WHERE c.player_id = r.player_id AND y.season_id = :s
                  -- a declined option season is never paid; a newer contract covers the season
                  AND y.option_decision IS DISTINCT FROM 'declined'
                ORDER BY c.signed_date DESC NULLS LAST LIMIT 1
            ) c ON true
            LEFT JOIN finance.salary_estimates e USING (contract_year_id)
            WHERE r.franchise_id = :f AND r.as_of = :d
            ORDER BY e.estimate_usd DESC NULLS LAST, p.full_name
            """
        ),
        {"f": franchise_id, "s": season_id, "d": as_of},
    ).all()
    lines = [PayrollLine(*r) for r in rows]
    for line in lines:
        # NBA's roster marks two-way players, and two-way contracts never count against the
        # cap, so the cap figure is known even when the contract's length was not reported.
        if line.estimate is None and line.roster_status == "two_way":
            line.method, line.estimate, line.low, line.high = "two_way_excluded", 0, 0, 0
            line.basis = (
                "NBA roster lists a two-way contract; two-ways do not count against the cap"
            )
    payroll = Payroll(name, season_id, str(as_of), lines)
    dead_money_rows = session.execute(
        text(
            """
            SELECT p.full_name, d.dead_money_kind, d.amount_usd, d.notes, d.source_url
            FROM finance.dead_money d
            JOIN ref.players p USING (player_id)
            WHERE d.franchise_id = :f AND d.season_id = :s
            ORDER BY d.amount_usd DESC
            """
        ),
        {"f": franchise_id, "s": season_id},
    ).all()
    payroll.dead_money_lines = [DeadMoneyLine(*r) for r in dead_money_rows]

    cap_hold_rows = session.execute(
        text(
            """
            SELECT p.full_name, c.hold_kind, c.amount_usd, c.notes
            FROM finance.cap_holds c
            LEFT JOIN ref.players p USING (player_id)
            WHERE c.franchise_id = :f AND c.season_id = :s
            ORDER BY c.amount_usd DESC
            """
        ),
        {"f": franchise_id, "s": season_id},
    ).all()
    payroll.cap_hold_lines = [CapHoldLine(*r) for r in cap_hold_rows]
    payroll.thresholds = {
        k: v
        for k, v in session.execute(
            text(
                "SELECT parameter, value_usd FROM finance.cba_parameters WHERE season_id = :s "
                "AND parameter IN ('salary_cap', 'tax_level', 'first_apron', 'second_apron')"
            ),
            {"s": season_id},
        )
    }
    return payroll
