"""CP-SAT trade search on synthetic rosters: every reported package must pass the rules engine."""

from __future__ import annotations

from swish.finance.trade_rules import CapLevels
from swish.trade.optimize import Asset, Team, search

M = 1_000_000
L = CapLevels(2025, 150 * M, 190 * M, 200 * M, 150 * M)


def test_search_finds_legal_value_gaining_packages() -> None:
    us = Team("AAA", 175 * M, [Asset(1, "a1", 30 * M, -5 * M), Asset(2, "a2", 10 * M, 2 * M),
                               Asset(3, "a3", 5 * M, 1 * M)])  # fmt: skip
    them = Team("BBB", 160 * M, [Asset(11, "b1", 28 * M, 10 * M), Asset(12, "b2", 12 * M, 1 * M),
                                 Asset(13, "b3", 40 * M, 20 * M)], untouchable={13})  # fmt: skip
    out = search(us, them, L, max_players=2, tolerance=20 * M, solutions=3, time_limit=5)
    assert out, "expected at least one package"
    for p in out:
        assert p["legal_us"] and p["legal_them"]
        assert 13 not in {a["player_id"] for a in p["receive"]}
    assert out[0]["value_change"] >= out[-1]["value_change"]
    assert out[0]["value_change"] == 15 * M  # a1 (-5M) for b1 (+10M)


def test_timeline_weights_make_win_win_trades_possible() -> None:
    vet = Asset(1, "veteran", 20 * M, 10 * M, value_future=2 * M)
    kid = Asset(11, "prospect", 20 * M, 4 * M, value_future=12 * M)
    contender = Team("AAA", 140 * M, [Asset(2, "filler", 1 * M, 0), kid], alpha=0.8)
    rebuilder = Team("BBB", 140 * M, [Asset(12, "filler2", 1 * M, 0), vet], alpha=0.2)
    # with alpha = 1 for both the trade is zero-sum: no package gains for both sides
    flat = search(Team("AAA", 140 * M, contender.assets), Team("BBB", 140 * M, rebuilder.assets),
                  L, max_players=1, solutions=1, time_limit=5)  # fmt: skip
    assert all(p["value_change"] > 0 and p["partner_value_change"] < 0 for p in flat) or not flat
    out = search(contender, rebuilder, L, max_players=1, solutions=1, time_limit=5)
    assert out, "expected a win-win package"
    p = out[0]
    assert [a["name"] for a in p["send"]] == ["prospect"]
    assert [a["name"] for a in p["receive"]] == ["veteran"]
    assert p["value_change"] > 0 and p["partner_value_change"] > 0
    assert p["legal_us"] and p["legal_them"]
