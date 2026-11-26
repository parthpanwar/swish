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

**Objective:** maximise our value change, subject to the partner's value change >=
``-tolerance``. Each team values a player as alpha x surplus now + (1 - alpha) x surplus two
seasons out, with its own alpha (contenders weight now, rebuilders the future), so trades that
help both sides exist. With alpha = 1 for both, surplus is zero-sum.

Every solution is re-checked with the full rules engine (``trade_rules.check_team``) before
it's reported as legal; the CP-SAT model is only a search approximation.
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
    value_future: int | None = None  # surplus two seasons out (None: same as value)

    def worth(self, alpha: float) -> int:
        """Value to a team that weights now by ``alpha`` and the future by 1 - alpha."""
        fut = self.value if self.value_future is None else self.value_future
        return round(alpha * self.value + (1 - alpha) * fut)


@dataclass
class Team:
    abbr: str
    pre_salary: int
    assets: list[Asset]
    untouchable: set[int] = field(default_factory=set)
    alpha: float = 1.0  # weight on value now (contender ~0.8, rebuilder ~0.2)


def _bands(
    m: cp_model.CpModel,
    out_k: Any,
    in_k: Any,
    levels: CapLevels,
    rules: dict[str, Any],
    pre_k: int,
    tag: str,
    apron_after: Any,
    n_out: Any = None,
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
    if n_out is not None:
        # sending two or more players is aggregation (2(e)(4) row H): not allowed above the
        # second apron after the trade
        second_k = levels.second_apron // 1000
        agg = m.new_bool_var(f"agg_{tag}")
        m.add(n_out >= 2).only_enforce_if(agg)
        m.add(n_out <= 1).only_enforce_if(agg.negated())
        m.add(post <= second_k).only_enforce_if([std, agg])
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
    require_gain: bool = True,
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
        n_u, n_t = sum(xu.values()), sum(xt.values())
        _bands(m, out_u, out_t, levels, rules, us.pre_salary // 1000, "u",
               m.new_bool_var("au"), n_u)  # fmt: skip
        _bands(m, out_t, out_u, levels, rules, them.pre_salary // 1000, "t",
               m.new_bool_var("at"), n_t)  # fmt: skip
        # each side values assets with its own timeline weight, so a trade can help both
        val_u = sum(xt[a.player_id] * (a.worth(us.alpha) // 1000) for a in them.assets) - sum(
            xu[a.player_id] * (a.worth(us.alpha) // 1000) for a in us.assets
        )
        val_t = sum(xu[a.player_id] * (a.worth(them.alpha) // 1000) for a in us.assets) - sum(
            xt[a.player_id] * (a.worth(them.alpha) // 1000) for a in them.assets
        )
        m.add(val_t >= -tolerance // 1000)
        if require_gain:
            m.add(val_u >= 1)  # our side must gain at least $1,000 of weighted value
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
            "value_change": sum(a.worth(us.alpha) for a in get)
            - sum(a.worth(us.alpha) for a in send),
            "partner_value_change": sum(a.worth(them.alpha) for a in send)
            - sum(a.worth(them.alpha) for a in get),
            "legal_us": cu.legal, "legal_them": ct.legal,
            "covered_by": {us.abbr: cu.covered_by, them.abbr: ct.covered_by},
            "status": "optimal" if st_ == cp_model.OPTIMAL else "feasible",
        })  # fmt: skip
    return found
