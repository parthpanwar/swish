import pytest

from swish.ingest.errors import SchemaDriftError
from swish.ingest.sources.nba_stats import players
from swish.ingest.sources.nba_stats.resultsets import parse_result_sets
from tests.fakes import result_set

PLAYER_HEADERS = [
    "PERSON_ID", "DISPLAY_LAST_COMMA_FIRST", "DISPLAY_FIRST_LAST", "ROSTERSTATUS",
    "FROM_YEAR", "TO_YEAR", "PLAYERCODE",
]  # fmt: skip


def test_parses_list_form() -> None:
    frames = parse_result_sets(result_set("X", ["A", "B"], [[1, 2], [3, None]]))
    assert list(frames["X"].columns) == ["A", "B"]
    assert len(frames["X"]) == 2


def test_parses_single_result_set_form() -> None:
    doc = {"resultSet": {"name": "Y", "headers": ["A"], "rowSet": [[1]]}}
    assert list(parse_result_sets(doc)) == ["Y"]


def test_parses_grouped_headers() -> None:
    doc = {
        "resultSets": {
            "name": "ShotLocations",
            "headers": [
                {"name": "SHOT_CATEGORY", "columnNames": ["Restricted Area", "Mid-Range"],
                 "columnSpan": 2, "columnsToSkip": 1},
                {"name": "columns", "columnNames": ["PLAYER_ID", "FGM", "FGA", "FGM", "FGA"]},
            ],
            "rowSet": [[1, 5, 9, 2, 6]],
        }
    }  # fmt: skip
    df = parse_result_sets(doc)["ShotLocations"]
    assert list(df.columns) == [
        "PLAYER_ID", "restricted_area__FGM", "restricted_area__FGA",
        "mid_range__FGM", "mid_range__FGA",
    ]  # fmt: skip


def test_row_width_mismatch_is_drift() -> None:
    with pytest.raises(SchemaDriftError):
        parse_result_sets(result_set("X", ["A", "B"], [[1]]))


def test_missing_result_sets_is_drift() -> None:
    with pytest.raises(SchemaDriftError):
        parse_result_sets({"message": "error"})


def test_players_parse() -> None:
    doc = result_set(
        "CommonAllPlayers",
        PLAYER_HEADERS,
        [
            [9000001, "Test, Alpha", "Alpha Test", 1, "2015", "2026", "alpha_test"],
            [9000002, "Test, Beta", "Beta Test", 0, "1998", "2003", "beta_test"],
        ],
    )
    recs = players.parse(doc)
    assert recs[0] == players.PlayerRecord("9000001", "Alpha Test", 2015, 2026)
    assert recs[1].to_year == 2003


def test_players_missing_column_is_drift() -> None:
    doc = result_set("CommonAllPlayers", ["PERSON_ID", "DISPLAY_FIRST_LAST"], [[1, "A"]])
    with pytest.raises(SchemaDriftError):
        players.parse(doc)


def test_players_duplicate_ids_rejected() -> None:
    row = [1, "T, A", "A T", 1, "2015", "2016", "x"]
    with pytest.raises(ValueError, match="duplicate"):
        players.parse(result_set("CommonAllPlayers", PLAYER_HEADERS, [row, row]))


def test_players_request_includes_nba_api_defaults() -> None:
    spec = players.request(2026)
    assert spec.endpoint == "commonallplayers"
    assert spec.params["Season"] == "2026-27"
    assert spec.params["IsOnlyCurrentSeason"] == 0
    assert "LeagueID" in spec.params
