"""Two-team trade search with OR-Tools CP-SAT (docs/05 §5.10).

**Decision variables:** a boolean for each player on each roster (sent or not).

**Hard constraints**, with money in integer $1,000s:
- salary matching for each side, linearised:
  - a team that stays under the cap passes;
  - otherwise incoming <= one of the Traded Player Exception bands, chosen by an indicator
    boolean: standard / aggregated (100% + allowance), expanded-small (200% + allowance and
    100% + scaled $7.5M + allowance), or expanded-large (125% + allowance).
  - The allowance is set to 0 when the team would sit above the first apron after the trade.
  - Bands the apron rules don't allow are dropped (not modelled here: transition-year rules).
- at most ``max_players`` sent per side, at least one player moving;
- untouchables never move.

**Objective:** maximise our value change (surplus change, $1,000s), subject to the partner's
value change >= ``-tolerance``. Every solution is re-checked with the full rules engine
(``trade_rules.check_team``) before it's reported as legal; the CP-SAT model is only a search
approximation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ortools.sat.python import cp_model

from swish.finance.trade_rules import CapLevels, check_team, load_rules


@dataclass(frozen=True)
class Asset:
    player_id: int
    name: str
    salary: int  # dollars
    value: int  # dollars of surplus (2026-27)


@dataclass
class Team:
    abbr: str
    pre_salary: int
    assets: list[Asset]
    untouchable: set[int] = field(default_factory=set)


def _bands(
    m: cp_model.CpModel,
    out_k: Any,
    in_k: Any,
    levels: CapLevels,
    rules: dict[str, Any],
    pre_k: int,
    tag: str,
    apron_after: Any,
) -> None:
    """Add the salary-matching disjunction for one side. Money in $1,000s."""
    cap_k = levels.salary_cap // 1000
    allowance = int(rules["allowance"]) // 1000
    scaled = int(rules["expanded_base"] * levels.salary_cap / levels.salary_cap_2023) // 1000
    first_k = levels.first_apron // 1000
    post = pre_k - out_k + in_k
    under = m.new_bool_var(f"under_{tag}")
    m.add(post <= cap_k).only_enforce_if(under)
    m.add(post > cap_k).only_enforce_if(under.negated())
    # the allowance is lost above the first apron (6(j)(3)); the expanded TPE (row E) is not
    # allowed above the first apron either
    a = m.new_int_var(0, allowance, f"allow_{tag}")
    m.add(a == allowance).only_enforce_if(apron_after.negated())
    m.add(a == 0).only_enforce_if(apron_after)
    m.add(post > first_k).only_enforce_if(apron_after)
    m.add(post <= first_k).only_enforce_if(apron_after.negated())
    std = m.new_bool_var(f"std_{tag}")
    exp_small = m.new_bool_var(f"exps_{tag}")
    exp_large = m.new_bool_var(f"expl_{tag}")
    m.add(in_k <= out_k + a).only_enforce_if(std)
    m.add(in_k <= 2 * out_k + a).only_enforce_if(exp_small)
    m.add(in_k <= out_k + scaled + a).only_enforce_if(exp_small)
    m.add(in_k * 4 <= 5 * out_k + 4 * a).only_enforce_if(exp_large)
    m.add_implication(exp_small, apron_after.negated())
    m.add_implication(exp_large, apron_after.negated())
    m.add_bool_or([under, std, exp_small, exp_large])


def search(
    us: Team,
    them: Team,
    levels: CapLevels,
    max_players: int = 3,
    tolerance: int = 0,
    solutions: int = 5,
    time_limit: float = 10.0,
) -> list[dict[str, Any]]:
    rules = load_rules()
    found: list[dict[str, Any]] = []
    banned: list[tuple[list[Any], list[Any]]] = []
    for _ in range(solutions):
        m = cp_model.CpModel()
        xu = {a.player_id: m.new_bool_var(f"u{a.player_id}") for a in us.assets}
        xt = {a.player_id: m.new_bool_var(f"t{a.player_id}") for a in them.assets}
        for pid in us.untouchable:
            if pid in xu:
                m.add(xu[pid] == 0)
        for pid in them.untouchable:
            if pid in xt:
                m.add(xt[pid] == 0)
        m.add(sum(xu.values()) <= max_players)
        m.add(sum(xt.values()) <= max_players)
        m.add(sum(xu.values()) >= 1)
        m.add(sum(xt.values()) >= 1)
        out_u = sum(xu[a.player_id] * (a.salary // 1000) for a in us.assets)
        out_t = sum(xt[a.player_id] * (a.salary // 1000) for a in them.assets)
        _bands(m, out_u, out_t, levels, rules, us.pre_salary // 1000, "u", m.new_bool_var("au"))
        _bands(m, out_t, out_u, levels, rules, them.pre_salary // 1000, "t", m.new_bool_var("at"))
        val_u = sum(xt[a.player_id] * (a.value // 1000) for a in them.assets) - sum(
            xu[a.player_id] * (a.value // 1000) for a in us.assets
        )
        m.add(-val_u >= -tolerance // 1000)  # partner's change = -ours (surplus is zero-sum)
        for su, st in banned:  # exclude earlier packages
            m.add_bool_or([v.negated() for v in su + st] + [
                v for v in list(xu.values()) + list(xt.values()) if v not in su + st
            ])  # fmt: skip
        m.maximize(val_u)
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = time_limit
        solver.parameters.num_workers = 8
        st_ = solver.solve(m)
        if st_ not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break
        su = [xu[a.player_id] for a in us.assets if solver.value(xu[a.player_id])]
        stt = [xt[a.player_id] for a in them.assets if solver.value(xt[a.player_id])]
        banned.append((su, stt))
        send = [a for a in us.assets if solver.value(xu[a.player_id])]
        get = [a for a in them.assets if solver.value(xt[a.player_id])]
        # full rules-engine re-check (the CP-SAT model is an approximation)
        cu = check_team(
            us.pre_salary, [a.salary for a in send], [a.salary for a in get], levels, rules
        )
        ct = check_team(
            them.pre_salary, [a.salary for a in get], [a.salary for a in send], levels, rules
        )
        found.append({
            "send": [a.__dict__ for a in send], "receive": [a.__dict__ for a in get],
            "value_change": sum(a.value for a in get) - sum(a.value for a in send),
            "legal_us": cu.legal, "legal_them": ct.legal,
            "covered_by": {us.abbr: cu.covered_by, them.abbr: ct.covered_by},
            "status": "optimal" if st_ == cp_model.OPTIMAL else "feasible",
        })  # fmt: skip
    return found
