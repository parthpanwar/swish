"""Season parser tests on synthetic, response-shaped payloads (not real data)."""

from typing import Any

import pytest

from swish.db.models.stats import ADVANCED_COLUMNS, BOX_COLUMNS
from swish.ingest.errors import SchemaDriftError
from swish.ingest.sources.nba_stats import season
from swish.ingest.sources.nba_stats.season import clean
from tests.fakes import result_set

BOX = [c.upper() for c in BOX_COLUMNS]


def box(pts: int) -> list[Any]:
    vals = {c: 1 for c in BOX}
    vals.update(MIN=240, FGM=pts // 2, FGA=pts, FG3M=0, FG3A=0, FTM=0, FTA=0, PTS=pts, PLUS_MINUS=0)
    return [vals[c] for c in BOX]


TL_HEAD = [
    "GAME_ID",
    "TEAM_ID",
    "TEAM_ABBREVIATION",
    "TEAM_NAME",
    "GAME_DATE",
    "MATCHUP",
    "WL",
    *BOX,
]


def team_log(rows: list[list[Any]]) -> dict[str, Any]:
    return result_set("LeagueGameLog", TL_HEAD, rows)


def empty(headers: list[str]) -> dict[str, Any]:
    return result_set("X", headers, [])


PL = empty(["GAME_ID", "TEAM_ID", "PLAYER_ID", *BOX])
BASE = empty(["PLAYER_ID", "TEAM_COUNT", "GP", "W", "L", "AGE", *BOX])
ADV = empty(["PLAYER_ID", *[c.upper() for c in ADVANCED_COLUMNS]])


def test_parse_builds_games_from_matchups() -> None:
    tl = team_log(
        [
            ["0022300001", 1, "AAA", "Alpha Ones", "2023-10-24", "AAA vs. BBB", "W", *box(110)],
            ["0022300001", 2, "BBB", "Beta Twos", "2023-10-24", "BBB @ AAA", "L", *box(100)],
        ]
    )
    parsed = season.parse_season(2023, "regular", tl, PL, BASE, ADV)
    g = parsed.games.loc["0022300001"]
    assert (g.home_team, g.away_team, g.home_pts, g.away_pts) == (1, 2, 110, 100)
    assert parsed.team_names == {1: ("Alpha Ones", "AAA"), 2: ("Beta Twos", "BBB")}


def test_parse_rejects_game_with_two_home_rows() -> None:
    tl = team_log(
        [
            ["0022300001", 1, "AAA", "A", "2023-10-24", "AAA vs. BBB", "W", *box(110)],
            ["0022300001", 2, "BBB", "B", "2023-10-24", "BBB vs. AAA", "L", *box(100)],
        ]
    )
    with pytest.raises(SchemaDriftError, match="one home or both neutral"):
        season.parse_season(2023, "regular", tl, PL, BASE, ADV)


def test_parse_rejects_unknown_matchup_format() -> None:
    tl = team_log([["0022300001", 1, "AAA", "A", "2023-10-24", "AAA v BBB", "W", *box(1)]])
    with pytest.raises(SchemaDriftError, match="MATCHUP"):
        season.parse_season(2023, "regular", tl, PL, BASE, ADV)


def test_missing_columns_is_drift() -> None:
    with pytest.raises(SchemaDriftError):
        season.parse_season(2023, "regular", empty(["GAME_ID"]), PL, BASE, ADV)


def test_season_requests() -> None:
    reqs = season.season_requests(2015, "playoffs", finalized=True)
    assert reqs.team_log.params["PlayerOrTeam"] == "T"
    assert reqs.player_log.params["PlayerOrTeam"] == "P"
    assert reqs.base.params["MeasureType"] == "Base"
    assert reqs.advanced.params["PerMode"] == "Totals"
    assert all(r.params["SeasonType"] == "Playoffs" and r.reuse_cache for r in reqs.all())
    assert not any(
        r.reuse_cache for r in season.season_requests(2026, "regular", finalized=False).all()
    )


def test_clean() -> None:
    import numpy as np

    assert clean(float("nan")) is None
    assert clean(np.int64(3)) == 3 and type(clean(np.int64(3))) is int
    assert clean("x") == "x"


def test_neutral_site_game_has_no_home_team() -> None:
    # e.g. international games and NBA Cup knockouts: both rows are listed as visitors.
    tl = team_log(
        [
            ["0022400147", 1, "AAA", "A", "2024-11-02", "AAA @ BBB", "W", *box(118)],
            ["0022400147", 2, "BBB", "B", "2024-11-02", "BBB @ AAA", "L", *box(98)],
            ["0022400148", 1, "AAA", "A", "2024-11-04", "AAA vs. BBB", "W", *box(100)],
            ["0022400148", 2, "BBB", "B", "2024-11-04", "BBB @ AAA", "L", *box(90)],
        ]
    )
    games = season.parse_season(2024, "regular", tl, PL, BASE, ADV).games
    neutral, normal = games.loc["0022400147"], games.loc["0022400148"]
    assert neutral.is_neutral_site and neutral.home_team is None and neutral.home_pts is None
    assert not normal.is_neutral_site and normal.home_team == 1


def test_unplayed_game_is_marked() -> None:
    no_result = box(0)
    no_result[BOX.index("MIN")] = 0
    tl = team_log(
        [
            ["0021201214", 1, "AAA", "A", "2013-04-16", "AAA vs. BBB", None, *no_result],
            ["0021201214", 2, "BBB", "B", "2013-04-16", "BBB @ AAA", None, *no_result],
            ["0021201215", 1, "AAA", "A", "2013-04-17", "AAA vs. BBB", "W", *box(100)],
            ["0021201215", 2, "BBB", "B", "2013-04-17", "BBB @ AAA", "L", *box(90)],
        ]
    )
    games = season.parse_season(2012, "regular", tl, PL, BASE, ADV).games
    assert not games.loc["0021201214"].was_played
    assert games.loc["0021201215"].was_played
