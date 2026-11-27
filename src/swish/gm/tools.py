"""AI GM tools (docs/05 §5.12). Each one wraps an existing SWISH function and returns compact
JSON. Every number in a tool result is what the API serves, with its kind (observed / assumed /
predicted / simulated) where the API labels it. The model may only state numbers that appear in
these results (``grounding.py`` enforces that)."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.api import app as api
from swish.api import schemas


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: dict[str, Any]  # JSON schema (OpenAPI subset, as Gemini function declarations)
    fn: Callable[..., Any]


def _obj(props: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": required or []}


S = {"type": "string"}
I = {"type": "integer"}  # noqa: E741
SORT = {"sort_by": S, "ascending": {"type": "boolean"}, "limit": I}


def _sort(
    rows: list[dict[str, Any]], sort_by: str | None, ascending: bool, limit: int | None
) -> list[dict[str, Any]]:
    if sort_by:
        rows = sorted(
            (r for r in rows if r.get(sort_by) is not None),
            key=lambda r: r[sort_by],
            reverse=not ascending,
        )
    return rows[: max(1, int(limit))] if limit else rows


def list_teams(
    session: Session, sort_by: str | None = None, ascending: bool = False, limit: int | None = None
) -> list[dict[str, Any]]:
    out = []
    for t in api.teams(session):
        th = {x.name: x.value for x in t.thresholds}
        out.append(
            {
                "team": t.abbreviation,
                "name": t.name,
                "payroll_estimate": t.payroll_estimate,
                "payroll_kind": "assumed (estimate; range low-high)",
                "payroll_low": t.payroll_low,
                "payroll_high": t.payroll_high,
                "cap_space_estimate": (th["salary_cap"] - t.payroll_estimate)
                if t.payroll_estimate is not None and "salary_cap" in th
                else None,
                "roster_size": t.roster_size,
                "missing_salaries": t.missing_salaries,
            }
        )
    return _sort(out, sort_by, ascending, limit)


def team_payroll(session: Session, team: str) -> dict[str, Any]:
    p = api.payroll(team.upper(), session)
    return {
        "team": p.abbreviation,
        "season": p.season_label,
        "total_estimate": p.total_estimate,
        "total_low": p.total_low,
        "total_high": p.total_high,
        "observed_total": p.observed_total,
        "thresholds": [t.model_dump() for t in p.thresholds],
        "players": [
            {
                "player_id": ln.player_id,
                "player": ln.player,
                "salary": ln.estimate,
                "kind": ln.kind,
                "status": ln.roster_status,
            }
            for ln in p.lines
        ],
    }


def search_players(session: Session, query: str) -> list[dict[str, Any]]:
    return [h.model_dump() for h in api.search_players(session, query)][:8]


def player_profile(session: Session, player_id: int) -> dict[str, Any]:
    p = api.player(int(player_id), session)
    reg = [s for s in p.seasons if s.season_type == "regular"][:2]
    return {
        "player_id": p.player_id,
        "name": p.name,
        "team": p.team,
        "draft": {"year": p.draft_year, "number": p.draft_number},
        "recent_seasons": [s.model_dump() for s in reg],
        "archetypes": [
            {"label": a.label, "membership": round(a.membership, 3)} for a in p.archetypes[:3]
        ],
        "swish_rapm_predicted": [r.model_dump() for r in p.ratings[:2]],
        "undervaluation_latest": p.undervaluation[0].model_dump() if p.undervaluation else None,
        "similar": [
            {"name": c.name, "season": c.season_label, "rank": c.rank} for c in p.similar[:5]
        ],
    }


def most_undervalued(session: Session, season: int, n: int = 10) -> list[dict[str, Any]]:
    rows = session.execute(
        text(
            "SELECT p.full_name, u.player_id, u.value::float, u.conventional::float,"
            " u.undervaluation::float, u.percentile::float FROM ml.player_undervaluation u"
            " JOIN ref.players p USING (player_id)"
            " WHERE u.model_id = (SELECT max(model_id) FROM ml.models"
            "  WHERE name = 'undervaluation' AND status = 'production')"
            " AND u.season_id = :s ORDER BY u.undervaluation DESC LIMIT :n"
        ),
        {"s": int(season), "n": max(1, min(int(n), 25))},
    ).all()
    return [
        {
            "player": r[0],
            "player_id": r[1],
            "impact_value": r[2],
            "conventional_value": r[3],
            "undervaluation": r[4],
            "percentile": r[5],
            "kind": "predicted",
        }
        for r in rows
    ]


def contract_surplus(session: Session, order: str = "best", n: int = 10) -> list[dict[str, Any]]:
    direction = "DESC" if order != "worst" else "ASC"
    rows = session.execute(
        text(
            "SELECT p.full_name, cs.player_id, cs.salary_usd, cs.market_value_usd, cs.surplus_usd,"
            " cs.par::float FROM ml.contract_surplus cs JOIN ref.players p USING (player_id)"
            " WHERE cs.model_id = (SELECT max(model_id) FROM ml.models"
            "  WHERE name = 'contract_surplus') AND cs.season_id = 2026"
            f" ORDER BY cs.surplus_usd {direction} LIMIT :n"
        ),
        {"n": max(1, min(int(n), 25))},
    ).all()
    return [
        {
            "player": r[0],
            "player_id": r[1],
            "salary_2026": r[2],
            "market_value_2026": r[3],
            "surplus_2026": r[4],
            "par": r[5],
            "kind": "predicted",
        }
        for r in rows
    ]


def season_outlook(
    session: Session, sort_by: str | None = None, ascending: bool = False, limit: int | None = None
) -> dict[str, Any]:
    s = api.season_sim(session)
    return {
        "kind": "simulated",
        "season": s.season_label,
        "iterations": s.iterations,
        "teams": _sort(
            [
                {
                    "team": t.abbreviation,
                    "conference": t.conference,
                    "wins_mean": t.wins_mean,
                    "wins_p10": t.wins_p10,
                    "wins_p90": t.wins_p90,
                    "p_playoffs": t.p_playoffs,
                    "p_title": t.p_title,
                    "pick_2027_p_first": t.pick_dist[0],
                    "pick_2027_expected_slot": t.pick_expected_slot,
                }
                for t in s.teams
            ],
            sort_by,
            ascending,
            limit,
        ),
    }


def franchise_outlook(session: Session, team: str, seasons: int = 5) -> dict[str, Any]:
    f = api.franchise_sim(session, team.upper(), max(1, min(int(seasons), 10)), 5000, 0.6)
    return {
        "kind": "simulated",
        "team": f.team,
        "assumptions": f.notes,
        "rows": [r.model_dump() for r in f.rows],
    }


def _pick_list(picks: list[str] | None) -> list[schemas.TradePick]:
    out = []
    for s in picks or []:
        a, y, r = str(s).upper().split("-")
        out.append(schemas.TradePick(original=a, year=int(y), round=int(r)))
    return out


def evaluate_trade(
    session: Session,
    team_a: str,
    team_b: str,
    a_sends: list[int] | None = None,
    b_sends: list[int] | None = None,
    a_picks: list[str] | None = None,
    b_picks: list[str] | None = None,
) -> dict[str, Any]:
    req = schemas.TradeRequest(
        sides=[
            schemas.TradeSide(
                team=team_a, players=[int(x) for x in a_sends or []], picks=_pick_list(a_picks)
            ),
            schemas.TradeSide(
                team=team_b, players=[int(x) for x in b_sends or []], picks=_pick_list(b_picks)
            ),
        ]
    )
    r = api.evaluate_trade(req, session)
    return {
        "issues": r.issues,
        "not_checked": r.not_checked,
        "legality": {
            k: {
                "status": v.status,
                "covered_by": v.covered_by,
                "outgoing": v.outgoing,
                "incoming": v.incoming,
                "post_salary": v.post_salary,
            }
            for k, v in r.legality.items()
        },
        "value": {
            k: {
                "surplus_change_2026": v.surplus_change_2026,
                "par_change": v.par_change,
                "pick_par4_change": v.pick_par4_change,
            }
            for k, v in r.value.items()
        },
        "kinds": "legality uses assumed salaries; surplus/PAR predicted; 2027 picks simulated",
    }


def search_trades(session: Session, us: str, them: str, max_players: int = 2) -> dict[str, Any]:
    r = api.search_trades(session, us, them, max(1, min(int(max_players), 3)), 0.0, 3)
    return {
        "kind": "predicted",
        "objective": r.objective,
        "packages": [
            {
                "send": [a.name for a in p.send],
                "receive": [a.name for a in p.receive],
                "value_change": p.value_change,
                "legal_us": p.legal_us,
                "legal_them": p.legal_them,
            }
            for p in r.packages
        ],
    }


def team_picks(session: Session, team: str) -> dict[str, Any]:
    r = api.team_picks(team.upper(), session)
    return {
        "kind": "observed (derived from cited NBA.com trade trackers since July 2021)",
        "team": r.team,
        "holds": [f"{h.year} R{h.round} {h.original}" + (f" ({h.protection})" if h.protection
                  else "") + (" [chain unclear]" if h.status == "inconsistent" else "")
                  for h in r.holds],
        "owed_to_others": [f"{h.year} R{h.round} to {h.holder}" + (
            f" ({h.protection})" if h.protection else "") for h in r.owed],
        "swaps_and_conditional_received": [m.description for m in
                                           r.swaps_received + r.conditional_received],
        "conditional_given_away": [m.description for m in r.conditional_given],
        "note": "held picks can still be encumbered by conditional picks given away",
    }  # fmt: skip


def trade_targets(session: Session, team: str, limit: int = 8) -> dict[str, Any]:
    r = api.trade_targets(team.upper(), session, max(1, min(int(limit), 15)))
    return r.model_dump()


def team_exceptions(session: Session, team: str) -> dict[str, Any]:
    r = api.team_exception_status(team.upper(), session)
    return {"kind": "assumed payroll range + cited CBA rules", **r.model_dump()}


def trade_season_impact(
    session: Session,
    team_a: str,
    team_b: str,
    a_sends: list[int] | None = None,
    b_sends: list[int] | None = None,
) -> dict[str, Any]:
    req = schemas.TradeRequest(sides=[
        schemas.TradeSide(team=team_a, players=[int(x) for x in a_sends or []]),
        schemas.TradeSide(team=team_b, players=[int(x) for x in b_sends or []]),
    ])  # fmt: skip
    return api.trade_impact(req, session).model_dump()


TOOLS: list[Tool] = [
    Tool(
        "list_teams",
        "Teams' 2026-27 payroll estimate, cap space estimate, roster size. Optional sort_by a "
        "field (payroll_estimate, cap_space_estimate), ascending (true = smallest first), limit.",
        _obj(SORT),
        list_teams,
    ),
    Tool(
        "team_payroll",
        "One team's payroll lines (salary per player, kind) and cap/tax/apron thresholds.",
        _obj({"team": S}, ["team"]),
        team_payroll,
    ),
    Tool(
        "search_players",
        "Find players by name; returns player_id, name, team.",
        _obj({"query": S}, ["query"]),
        search_players,
    ),
    Tool(
        "player_profile",
        "A player's draft year and pick number, team, recent box score, archetypes, "
        "SWISH-RAPM impact rating, "
        "undervaluation and most similar players.",
        _obj({"player_id": I}, ["player_id"]),
        player_profile,
    ),
    Tool(
        "most_undervalued",
        "Players whose impact most exceeds their box-score reputation in a "
        "season (season_id = start year, e.g. 2025 for 2025-26).",
        _obj({"season": I, "n": I}, ["season"]),
        most_undervalued,
    ),
    Tool(
        "contract_surplus",
        "2026-27 contract surplus leaders: order 'best' (bargains) or 'worst' (overpaid).",
        _obj({"order": S, "n": I}),
        contract_surplus,
    ),
    Tool(
        "season_outlook",
        "Simulated 2026-27 wins, playoff and title odds, 2027 pick odds for every team. "
        "Optional sort_by a field (wins_mean, p_title, p_playoffs, pick_2027_p_first), "
        "ascending (true = smallest first), limit.",
        _obj(SORT),
        season_outlook,
    ),
    Tool(
        "franchise_outlook",
        "Simulated multi-season wins outlook for one team (labelled assumptions).",
        _obj({"team": S, "seasons": I}, ["team"]),
        franchise_outlook,
    ),
    Tool(
        "evaluate_trade",
        "Check a two-team trade: CBA salary matching and each side's value "
        "change. Players by player_id; picks as 'ORIG-YEAR-ROUND' e.g. 'BOS-2027-1'.",
        _obj(
            {
                "team_a": S,
                "team_b": S,
                "a_sends": {"type": "array", "items": I},
                "b_sends": {"type": "array", "items": I},
                "a_picks": {"type": "array", "items": S},
                "b_picks": {"type": "array", "items": S},
            },
            ["team_a", "team_b"],
        ),
        evaluate_trade,
    ),
    Tool(
        "team_picks",
        "A team's 2027-2033 draft picks: which it holds (own and others'), which it owes, "
        "and swaps or conditional picks received. Derived from the cited trade ledger.",
        _obj({"team": S}, ["team"]),
        team_picks,
    ),
    Tool(
        "trade_targets",
        "Discovery: a team's archetype gaps versus the strongest simulated teams, and players "
        "on other teams who fill them with positive contract surplus (leads, not advice).",
        _obj({"team": S, "limit": I}, ["team"]),
        trade_targets,
    ),
    Tool(
        "team_exceptions",
        "Which salary-cap exceptions (non-taxpayer / taxpayer / room mid-level, bi-annual) a "
        "team can use now, and how much, from its payroll range and the CBA apron rules.",
        _obj({"team": S}, ["team"]),
        team_exceptions,
    ),
    Tool(
        "trade_season_impact",
        "Simulate this season with a trade's players moved: each team's wins, playoff and title "
        "odds before and after (simulated). Players by player_id.",
        _obj(
            {
                "team_a": S,
                "team_b": S,
                "a_sends": {"type": "array", "items": I},
                "b_sends": {"type": "array", "items": I},
            },
            ["team_a", "team_b"],
        ),
        trade_season_impact,
    ),
    Tool(
        "search_trades",
        "Search salary-legal player packages between two teams that raise "
        "the first team's contract surplus.",
        _obj({"us": S, "them": S, "max_players": I}, ["us", "them"]),
        search_trades,
    ),
]
BY_NAME = {t.name: t for t in TOOLS}


# ---- human-readable tool results ------------------------------------------------------------
# The model copies numbers as tools give them, so money and probabilities are formatted here
# ($48.97M, 34.8%). The grounding checker accepts these forms (M scaling, % = share x 100).

_MONEY_KEY = re.compile(
    r"salary|payroll|cap_space|surplus|market_value|total|outgoing|incoming|amount|usable"
    r"|value_change|max_incoming|^value$|^limit$|used_after"
)
_SHARE_KEY = re.compile(r"^p_|prob|_odds|p_first|_share$|^share|membership|percentile")
_SKIP_KEY = re.compile(r"(^|_)id$|_ids$|season|year|round|slot|wins|games|iterations|par")


def _money(v: int | float) -> str:
    return f"{'-' if v < 0 else ''}${abs(v) / 1e6:.2f}M"


# plain-English keys, so the model has no field names to copy into answers
FRIENDLY = {
    "wins_mean": "projected_wins", "wins_p10": "wins_low_end_10pct",
    "wins_p90": "wins_high_end_90pct", "wins_p50": "median_wins", "p_playoffs": "playoff_odds",
    "p_finals": "finals_odds", "p_title": "title_odds", "p_winning_record": "winning_record_odds",
    "post_salary": "payroll_after_trade", "pre_salary": "payroll_before_trade",
    "strength_mean": "team_strength_margin", "surplus_2026": "contract_surplus_2026_27",
    "salary_2026": "salary_2026_27", "market_value_2026": "market_value_2026_27",
    "covered_by": "salary_matching_rule", "pick_2027_p_first": "odds_of_no1_pick_2027",
}  # fmt: skip


def humanize(x: Any, key: str = "", parent: str = "") -> Any:
    """Format money (dollars >= 10,000 under money-like keys) as $X.XXM and probabilities
    (0-1 under probability-like keys, or before/after/change of one) as percentages, and give
    keys plain names (formatting uses the original key, then the key is renamed)."""
    if isinstance(x, dict):
        return {FRIENDLY.get(str(k), str(k)): humanize(v, str(k), key or parent)
                for k, v in x.items()}  # fmt: skip
    if isinstance(x, list):
        return [humanize(v, key, parent) for v in x]
    if isinstance(x, bool) or not isinstance(x, int | float):
        return x
    k = key.lower()
    share_ctx = _SHARE_KEY.search(k) or (
        k in ("before", "after", "change") and _SHARE_KEY.search(parent.lower())
    )
    if share_ctx and not _SKIP_KEY.search(k) and -1.0 <= x <= 1.0:
        return f"{x * 100:.1f}%"
    money_ctx = _MONEY_KEY.search(k) or (
        k in ("before", "after", "change") and _MONEY_KEY.search(parent.lower())
    )
    if money_ctx and not _SKIP_KEY.search(k) and abs(x) >= 10_000:
        return _money(x)
    return x
