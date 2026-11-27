"""Salary matching on synthetic cap levels (not a real season's figures)."""

from __future__ import annotations

from swish.finance.trade_rules import CapLevels, check_team, load_rules

M = 1_000_000
L = CapLevels(season_id=2025, salary_cap=150 * M, first_apron=190 * M, second_apron=200 * M,
              salary_cap_2023=150 * M)  # fmt: skip
RULES = load_rules()


def test_rules_file_cites_source() -> None:
    assert RULES["source"].startswith("https://")
    assert RULES["allowance"] == 250_000


def test_under_cap_after_trade_is_legal() -> None:
    c = check_team(140 * M, [5 * M], [12 * M], L, RULES)
    assert c.legal and c.covered_by == "under_cap"


def test_expanded_small_salary_doubles() -> None:
    # 5M out: lesser of 200%+250k (10.25M) and 100%+7.5M+250k (12.75M) = 10.25M
    c = check_team(170 * M, [5 * M], [10_250_000], L, RULES)
    assert c.legal and c.covered_by == "expanded"
    assert not check_team(170 * M, [5 * M], [10_250_001], L, RULES).legal


def test_expanded_large_salary_125pct() -> None:
    # 40M out: y = 47.75M, z = 50.25M -> 50.25M
    c = check_team(160 * M, [40 * M], [50 * M], L, RULES)
    assert c.legal and c.covered_by == "expanded"


def test_above_first_apron_loses_expanded_and_allowance() -> None:
    c = check_team(185 * M, [10 * M], [11 * M], L, RULES)  # post 186M < 190M: expanded fine
    assert c.legal
    c = check_team(195 * M, [10 * M], [10 * M + 1], L, RULES)  # post > first apron
    assert not c.legal
    std = next(o for o in c.options if o.exception == "standard")
    assert std.allowed and std.max_incoming == 10 * M  # allowance reduced to 0
    assert check_team(195 * M, [10 * M], [10 * M], L, RULES).covered_by == "standard"


def test_second_apron_blocks_aggregation() -> None:
    c = check_team(205 * M, [5 * M, 5 * M], [9 * M], L, RULES)
    agg = next(o for o in c.options if o.exception == "aggregated_standard")
    assert not agg.allowed and not c.legal
    assert check_team(195 * M, [5 * M, 5 * M], [9 * M], L, RULES).legal  # below second apron


def test_transition_only_in_2023() -> None:
    l23 = CapLevels(2023, 150 * M, 190 * M, 200 * M, 150 * M)
    names = {o.exception for o in check_team(170 * M, [10 * M], [11 * M], l23, RULES).options}
    assert "transition" in names
    assert "transition" not in {
        o.exception for o in check_team(170 * M, [10 * M], [11 * M], L, RULES).options
    }
    # 2023-24: rows F-J did not hard-cap; standard stays allowed above the second apron
    c = check_team(210 * M, [10 * M], [10 * M], l23, RULES)
    assert c.legal and c.covered_by in {"standard", "transition"}


def test_cash_limit_and_second_apron() -> None:
    from swish.finance.trade_rules import check_cash

    assert check_cash(7 * M, 0, True, 180 * M, L, RULES).legal  # limit 7.725M on a 150M cap
    c = check_cash(5 * M, 3 * M, False, 180 * M, L, RULES)  # received, not netted
    assert not c.legal and c.limit == 7_725_000
    assert not check_cash(1 * M, 0, True, 205 * M, L, RULES).legal  # paying above second apron
    assert check_cash(1 * M, 0, False, 205 * M, L, RULES).legal  # receiving is fine


def test_no_incoming_salary_needs_no_matching() -> None:
    c = check_team(205 * M, [10 * M], [], L, RULES)  # above the second apron, sending salary out
    assert c.legal and c.covered_by == "no_incoming_salary"
    assert check_team(205 * M, [], [], L, RULES).legal  # picks-only trade


def test_stored_tpe_absorbs_one_player() -> None:
    # over the first apron, no outgoing salary: illegal without an exception
    assert not check_team(195 * M, [], [3 * M], L, RULES).legal
    c = check_team(195 * M, [], [3 * M], L, RULES, stored_tpe=4 * M)
    assert c.legal and c.covered_by == "stored_tpe"
    # above the first apron after the trade the allowance is 0: TPE must cover it alone
    assert not check_team(195 * M, [], [4 * M + 1], L, RULES, stored_tpe=4 * M).legal
    # one player only
    assert not check_team(195 * M, [], [1 * M, 1 * M], L, RULES, stored_tpe=4 * M).legal
