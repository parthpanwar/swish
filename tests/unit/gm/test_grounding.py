"""Grounding validator on synthetic tool results."""

from __future__ import annotations

from swish.gm.grounding import check

RESULTS = [
    {"team": "BOS", "payroll_estimate": 201312283, "p_title": 0.28, "wins_mean": 56.5},
    [{"player": "Derrick White", "salary": 30300000, "surplus_2026": 24660864, "par": 291.0}],
    {"season": "2026-27"},
]
NAMES = {"Derrick White", "Jayson Tatum", "Coby White"}


def test_grounded_answer_passes() -> None:
    a = (
        "In 2026-27 Boston's payroll is about $201.3M and the sim gives a 28% title chance "
        "(56.5 wins on average). Derrick White earns $30.3 million with +$24.7M surplus "
        "and 291 PAR. Two of the top 5 options are legal."
    )
    r = check(a, RESULTS, player_names=NAMES)
    assert r.ok, r
    assert r.numbers_checked >= 6


def test_made_up_numbers_and_names_are_flagged() -> None:
    a = "Boston wins 61.2 games, a 35% title chance, and Jayson Tatum is worth $45M in 2027-28."
    r = check(a, RESULTS, player_names=NAMES)
    assert not r.ok
    assert {"61.2", "35%", "$45M", "2027-28"} <= set(r.ungrounded_numbers)
    assert r.ungrounded_names == ["Jayson Tatum"]


def test_numbers_from_the_question_are_allowed() -> None:
    r = check("Under a $15M budget, nothing fits.", RESULTS, question="anything under $15M?")
    assert r.ok


def test_statistical_labels_are_not_data_claims() -> None:
    a = "Boston: 56.5 wins (80% band; 10th-90th percentile shown), 90th percentile outcome above."
    assert check(a, RESULTS).ok
    assert not check("Boston wins 90 games.", RESULTS).ok


def test_season_labels_from_season_ids() -> None:
    res = [{"season_id": 2027, "wins_p50": 45.0}]
    assert check("In 2027-28 the median is 45 wins.", res).ok
    assert not check("In 2027-29 the median is 45 wins.", res).ok  # not a real season label
    assert not check("In 2030-31 the median is 45 wins.", res).ok  # season id not in results


def test_humanized_tool_results_stay_grounded() -> None:
    from swish.gm.tools import humanize

    raw = {"legality": {"DAL": {"incoming": 48967380, "post_salary": 205340970}},
           "teams": {"DAL": {"p_playoffs": {"before": 0.227, "after": 0.5747},
                             "wins_mean": {"before": 39.0, "after": 44.6}}},
           "player_id": 1185, "season_id": 2026}  # fmt: skip
    h = humanize(raw)
    assert h["legality"]["DAL"]["incoming"] == "$48.97M"
    assert h["legality"]["DAL"]["payroll_after_trade"] == "$205.34M"
    assert h["teams"]["DAL"]["playoff_odds"]["after"] == "57.5%"
    assert h["teams"]["DAL"]["projected_wins"]["after"] == 44.6  # wins aren't money or odds
    assert h["player_id"] == 1185 and h["season_id"] == 2026
    a = "Dallas takes in $49.0M, playoff odds rise from 22.7% to 57.5%, wins 39.0 to 44.6."
    assert check(a, [h]).ok


def test_negative_formatted_money_is_grounded() -> None:
    res = [{"value": {"DAL": {"surplus_change_2026": "-$6.15M"}}}]
    assert check("Dallas loses $6.15M of surplus (-$6.15M).", res).ok
    assert not check("Dallas loses -$7.15M of surplus.", res).ok
