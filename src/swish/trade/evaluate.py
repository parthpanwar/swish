"""Two-team trade evaluation: CBA legality kept separate from value change.

**Legality** (``swish.finance.trade_rules``):
- salary matching for each team, from its payroll (assumption-layer salary estimates, with each
  outgoing and incoming salary at its estimate);
- re-checked at the low and high ends of the salary ranges, so a result that depends on
  uncertain salaries is flagged "uncertain";
- cash under 8(a).

**Value** (per team; incoming minus outgoing):
- **Players:** 2026-27 contract surplus from the latest ``contract_surplus`` model, plus points
  above replacement.
- **Picks:** a 2027 first is valued from the latest season simulation (P(slot) x the
  value-by-slot curve). Other picks get the curve's average over slots 1-30 (firsts) or 31-60
  (seconds), labelled ``assumed``. Protections aren't modelled.

**Not checked yet:** roster limits, trade-eligibility dates, the Stepien rule, the 7-year pick
window, aggregation timing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.finance.payroll import team_payroll
from swish.finance.trade_rules import CapLevels, check_cash, check_team, levels_for, load_rules
from swish.models.team_strength.run import pick_values
from swish.models.valuation import basis as b

RANGE_NOTE = "legal at some ends of the salary ranges and not others"
AVG_NOTE = "league-average slot value (no team projection for this draft)"


@dataclass
class PickRef:
    original: str
    year: int
    round: int


@dataclass
class Side:
    team: str
    players: list[int] = field(default_factory=list)  # player_ids sent
    picks: list[PickRef] = field(default_factory=list)  # picks sent
    cash: int = 0  # cash sent


def _surplus(session: Session) -> dict[int, dict[str, float]]:
    rows = session.execute(
        text(
            "SELECT cs.player_id, cs.par::float, cs.surplus_usd, cs.surplus_low_usd,"
            " cs.surplus_high_usd FROM ml.contract_surplus cs"
            " WHERE cs.model_id ="
            " (SELECT max(model_id) FROM ml.models WHERE name = 'contract_surplus')"
            " AND cs.season_id = :s"
        ),
        {"s": 2026},
    ).all()
    return {int(r[0]): {"par": r[1], "surplus": r[2], "low": r[3], "high": r[4]} for r in rows}


def _pick_2027(session: Session) -> dict[str, dict[str, Any]]:
    rows = session.execute(
        text(
            "SELECT t.abbreviation, o.pick_value, o.run_id FROM sim.team_outcomes o"
            " JOIN ref.teams t ON t.franchise_id = o.franchise_id"
            " AND (upper_inf(t.valid_during) OR upper(t.valid_during) > current_date)"
            " WHERE o.run_id = (SELECT max(run_id) FROM sim.season_runs)"
        )
    ).all()
    return {str(a): {**dict(v), "run_id": int(r)} for a, v, r in rows}


def evaluate(session: Session, a: Side, b_: Side, season: int) -> dict[str, Any]:
    rules = load_rules()
    levels: CapLevels = levels_for(session, season)
    pay = {s.team: team_payroll(session, s.team, season) for s in (a, b_)}
    sal = {
        s.team: {ln.player_id: ln for ln in pay[s.team].lines if ln.player_id is not None}
        for s in (a, b_)
    }
    issues: list[str] = []
    for s in (a, b_):
        for pid in s.players:
            if pid not in sal[s.team]:
                issues.append(f"player {pid} is not on {s.team}'s roster")
            elif sal[s.team][pid].estimate is None:
                issues.append(
                    f"{sal[s.team][pid].player}: no salary estimate, so matching can't be checked"
                )
    legality: dict[str, Any] = {}
    if not issues:
        for s, o in ((a, b_), (b_, a)):
            res = {}
            for which in ("estimate", "low", "high"):
                out_sal = [int(getattr(sal[s.team][p], which) or 0) for p in s.players]
                in_sal = [int(getattr(sal[o.team][p], which) or 0) for p in o.players]
                c = check_team(pay[s.team].total(which), out_sal, in_sal, levels, rules)
                res[which] = c
            est = res["estimate"]
            agree = len({res[w].legal for w in res}) == 1
            cash = None
            if s.cash or o.cash:
                cash = check_cash(s.cash + o.cash, 0, s.cash > 0, est.post_salary, levels, rules)
            legality[s.team] = {
                "legal": est.legal and (cash is None or cash.legal),
                "status": ("legal" if est.legal else "illegal") if agree else "uncertain",
                "covered_by": est.covered_by,
                "outgoing": est.outgoing,
                "incoming": est.incoming,
                "pre_salary": pay[s.team].total(),
                "post_salary": est.post_salary,
                "options": [o_.__dict__ for o_ in est.options],
                "notes": est.notes,
                "cash": cash.__dict__ if cash else None,
                "salary_range_note": None if agree else RANGE_NOTE,
            }

    sp = _surplus(session)
    p27 = _pick_2027(session)
    rapm_id = int(
        session.execute(
            text(
                "SELECT model_id FROM ml.models WHERE name = 'rapm' AND status = 'production'"
                " ORDER BY model_id DESC LIMIT 1"
            )
        ).scalar_one()
    )
    rep = b.replacement_level(session, rapm_id, season)
    curve = pick_values(session, rapm_id, rep.net)
    out_curve = b.slot_curve(
        b.pick_outcomes(b.drafted(session, 2012, 2021), b.ratings(session, rapm_id), rep.net)
    )
    avg1 = float(curve.mean())
    avg2 = float(out_curve["fitted_par4"].to_numpy()[30:60].mean())

    def player_value(team: str, pid: int) -> dict[str, Any]:
        ln = sal[team].get(pid)
        v = sp.get(pid)
        return {
            "player_id": pid,
            "player": ln.player if ln else str(pid),
            "salary": ln.estimate if ln else None,
            "par": round(v["par"], 1) if v else None,
            "surplus_2026": int(v["surplus"]) if v else None,
            "surplus_low": int(v["low"]) if v else None,
            "surplus_high": int(v["high"]) if v else None,
            "kind": "predicted" if v else "missing",
        }

    def pick_value(p: PickRef) -> dict[str, Any]:
        if p.round == 1 and p.year == 2027 and p.original in p27:
            v = p27[p.original]
            return {
                **p.__dict__,
                "par4": v["expected_par4"],
                "par4_p10": v["p10_par4"],
                "par4_p90": v["p90_par4"],
                "expected_slot": v["expected_slot"],
                "kind": "simulated",
                "basis": f"sim run {v['run_id']}",
            }
        avg = avg1 if p.round == 1 else avg2
        return {**p.__dict__, "par4": round(avg, 1), "kind": "assumed", "basis": AVG_NOTE}

    value = {}
    for s, o in ((a, b_), (b_, a)):
        gets = [player_value(o.team, p) for p in o.players]
        gives = [player_value(s.team, p) for p in s.players]
        picks_in = [pick_value(p) for p in o.picks]
        picks_out = [pick_value(p) for p in s.picks]

        def tot(xs: list[dict[str, Any]], k: str) -> float:
            return float(sum(x[k] or 0 for x in xs))

        value[s.team] = {
            "receives": {"players": gets, "picks": picks_in, "cash": o.cash},
            "sends": {"players": gives, "picks": picks_out, "cash": s.cash},
            "surplus_change_2026": int(tot(gets, "surplus_2026") - tot(gives, "surplus_2026")),
            "par_change": round(tot(gets, "par") - tot(gives, "par"), 1),
            "pick_par4_change": round(tot(picks_in, "par4") - tot(picks_out, "par4"), 1),
        }
    return {
        "season_id": season,
        "issues": issues,
        "legality": legality,
        "value": value,
        "not_checked": [
            "roster limits",
            "trade-eligibility dates",
            "Stepien rule",
            "7-year pick window",
            "aggregation timing",
            "pick protections",
        ],
    }


def _alphas(session: Session) -> dict[str, float]:
    """Timeline weight per team from the latest season simulation: contenders value now."""
    rows = session.execute(
        text(
            "SELECT t.abbreviation, o.p_playoffs::float FROM sim.team_outcomes o"
            " JOIN ref.teams t ON t.franchise_id = o.franchise_id"
            " AND (upper_inf(t.valid_during) OR upper(t.valid_during) > current_date)"
            " WHERE o.run_id = (SELECT max(run_id) FROM sim.season_runs)"
        )
    ).all()
    return {str(a): 0.2 + 0.6 * float(p) for a, p in rows}


def search_trades(
    session: Session,
    us: str,
    them: str,
    season: int,
    max_players: int = 3,
    tolerance: int = 0,
    solutions: int = 5,
    untouchable: set[int] | None = None,
) -> dict[str, Any]:
    """CP-SAT search over two real rosters. Players without a salary estimate or a surplus
    value can't be priced, so they're left out (and listed)."""
    from swish.models.valuation.market import values_now_future
    from swish.trade.optimize import Asset, Team, search

    levels = levels_for(session, season)
    rapm_id = int(session.execute(text(
        "SELECT model_id FROM ml.models WHERE name = 'rapm' AND status = 'production'"
        " ORDER BY model_id DESC LIMIT 1")).scalar_one())  # fmt: skip
    vf = values_now_future(session, rapm_id, season)
    vals = {
        int(p): (float(n), float(f))
        for p, n, f in zip(vf.player_id, vf.surplus, vf.surplus_future, strict=True)
    }
    alphas = _alphas(session)
    teams = []
    skipped: list[str] = []
    for abbr in (us, them):
        p = team_payroll(session, abbr, season)
        assets = []
        for ln in p.lines:
            if ln.player_id is None or ln.roster_status == "two_way":
                continue
            if ln.estimate is None or ln.player_id not in vals:
                skipped.append(f"{abbr} {ln.player}")
                continue
            now_v, fut_v = vals[ln.player_id]
            assets.append(Asset(ln.player_id, ln.player, int(ln.estimate), int(now_v),
                                int(fut_v)))  # fmt: skip
        teams.append(Team(abbr, p.total(), assets, untouchable or set(), alphas.get(abbr, 0.5)))
    found = search(
        teams[0],
        teams[1],
        levels,
        max_players=max_players,
        tolerance=tolerance,
        solutions=solutions,
    )
    return {
        "us": us,
        "them": them,
        "season_id": season,
        "packages": found,
        "skipped_unpriced": skipped,
        "alphas": {t.abbr: round(t.alpha, 2) for t in teams},
        "objective": "maximise our value change; partner's own value change >= -tolerance. Each "
        "team weights surplus now by alpha = 0.2 + 0.6 x P(playoffs) and surplus two seasons out "
        "by 1 - alpha",
    }
