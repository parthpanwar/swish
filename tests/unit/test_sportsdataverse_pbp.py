"""SportsDataverse release rows -> our playbyplayv3 actions (synthetic rows, no real data)."""

from __future__ import annotations

import pandas as pd

from swish.ingest.sources.sportsdataverse import pbp as sdv


def row(i: int, game: str, **kw: object) -> dict[str, object]:
    base: dict[str, object] = {
        "game_id": game, "order_index": i, "action_id": i + 1, "action_number": i + 1,
        "period": 1, "clock": "PT11M00.00S", "team_id": 100, "person_id": 7,
        "player_name": "Seven", "player_name_i": "S. Seven", "location": "h",
        "action_type": "Missed Shot", "sub_type": "Jump Shot", "description": "MISS Seven",
        "is_field_goal": 1, "shot_result": "Missed", "shot_value": 2, "shot_distance": 12,
        "x_legacy": 10, "y_legacy": 20, "score_home": "", "score_away": "",
        "off_player_1": 999,  # release-derived lineup columns are ignored
    }  # fmt: skip
    base.update(kw)
    return base


def test_rows_become_v3_actions_in_feed_order_for_wanted_games_only() -> None:
    df = pd.DataFrame(
        [
            row(
                1,
                "0022100002",
                action_type="Made Shot",
                shot_result="Made",
                score_home="2",
                score_away="0",
                description="Seven 12' Jump Shot (2 PTS)",
            ),
            row(0, "0022100002"),
            row(0, "0012100001"),  # preseason game: not wanted
        ]
    )
    out = dict(sdv.games(df, {"0022100002"}))
    assert list(out) == ["0022100002"]
    acts = out["0022100002"]
    assert [a.action_id for a in acts] == [1, 2]  # sorted by order_index
    assert acts[0].score_home is None and acts[1].score_home == 2
    assert acts[1].is_field_goal and acts[1].elapsed_sec == 60


def test_integer_game_ids_are_zero_padded_and_file_names_use_ending_year() -> None:
    df = pd.DataFrame([row(0, 22100002)])  # type: ignore[arg-type]
    assert list(dict(sdv.games(df, {"0022100002"}))) == ["0022100002"]
    assert sdv.file_name(2010) == "nba_play_by_play_2011.parquet"
