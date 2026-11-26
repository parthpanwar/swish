"""Stint reconstruction from synthetic, playbyplayv3-shaped actions (no real data)."""

from __future__ import annotations

from typing import Any

import pytest

from swish.ingest.sources.nba_stats import pbp

HOME, AWAY = 100, 200
H = [11, 12, 13, 14, 15]
V = [21, 22, 23, 24, 25]
BENCH_H, BENCH_V = 16, 26
NAMES = {i: f"Player{i}" for i in [*H, *V, BENCH_H, BENCH_V]}
SIDE_OF = {HOME: "h", AWAY: "v"}
ROSTER = {"h": {*H, BENCH_H}, "v": {*V, BENCH_V}}
BOX = {
    "h": [(p, "First", NAMES[p]) for p in sorted(ROSTER["h"])],
    "v": [(p, "First", NAMES[p]) for p in sorted(ROSTER["v"])],
}


class Feed:
    """Builds actions in feed order; scores are tracked so made shots carry the new score."""

    def __init__(self) -> None:
        self.actions: list[dict[str, Any]] = []
        self.score = {"h": 0, "v": 0}

    def add(self, period: int, clock: str, side: str, person: int, kind: str, **kw: Any) -> None:
        team = HOME if side == "h" else AWAY
        pts = kw.pop("pts", 0)
        if pts:
            self.score[side] += pts
        scored = bool(pts) or kw.pop("score", False)
        self.actions.append(
            {
                "actionId": len(self.actions) + 1,
                "actionNumber": len(self.actions) + 1,
                "period": period,
                "clock": clock,
                "teamId": team if person else 0,
                "personId": person or team,
                "playerName": NAMES.get(person, ""),
                "playerNameI": f"F. {NAMES[person]}" if person in NAMES else "",
                "location": side,
                "actionType": kind,
                "subType": kw.pop("sub_type", ""),
                "description": kw.pop("description", ""),
                "isFieldGoal": int(kind in ("Made Shot", "Missed Shot")),
                "shotResult": "Made" if kind == "Made Shot" else "",
                "shotValue": 0,
                "scoreHome": str(self.score["h"]) if scored else "",
                "scoreAway": str(self.score["v"]) if scored else "",
            }
        )

    def period_marker(self, period: int, clock: str, sub_type: str) -> None:
        self.actions.append(
            {
                "actionId": len(self.actions) + 1, "actionNumber": len(self.actions) + 1,
                "period": period, "clock": clock, "teamId": 0, "personId": 0,
                "playerName": "", "playerNameI": "", "location": "", "actionType": "period",
                "subType": sub_type, "description": "", "isFieldGoal": 0, "shotResult": "",
                "shotValue": 0,
                "scoreHome": str(self.score["h"]) if sub_type == "end" else "",
                "scoreAway": str(self.score["v"]) if sub_type == "end" else "",
            }
        )  # fmt: skip

    def parsed(self) -> list[pbp.Action]:
        return pbp.parse_actions({"game": {"gameId": "x", "actions": self.actions}})


def one_period_game(*, bench_h_silent: bool = False) -> Feed:
    f = Feed()
    f.period_marker(1, "PT12M00.00S", "start")
    for i, p in enumerate(H):
        if not (bench_h_silent and p == 15):
            f.add(1, f"PT11M{50 - i:02d}.00S", "h", p, "Foul")
    for i, p in enumerate(V):
        f.add(1, f"PT11M{40 - i:02d}.00S", "v", p, "Foul")
    f.add(1, "PT11M00.00S", "h", 11, "Made Shot", pts=2)
    f.add(1, "PT10M30.00S", "v", 21, "Missed Shot")
    f.add(1, "PT10M28.00S", "v", 22, "Rebound")  # offensive: same side missed
    f.add(1, "PT10M20.00S", "v", 22, "Made Shot", pts=3)
    # substitution at 6:00: bench 16 comes on for 12
    f.add(
        1, "PT06M00.00S", "h", 12, "Substitution",
        description=f"SUB: {NAMES[BENCH_H]} FOR {NAMES[12]}",
    )  # fmt: skip
    f.add(1, "PT05M00.00S", "h", 16, "Turnover")
    f.add(1, "PT04M00.00S", "v", 23, "Free Throw", sub_type="Free Throw 1 of 2", pts=1)
    f.add(
        1, "PT04M00.00S", "v", 23, "Free Throw", sub_type="Free Throw 2 of 2",
        description="MISS Player23 Free Throw 2 of 2",
    )  # fmt: skip
    f.add(1, "PT03M58.00S", "h", 13, "Rebound")  # defensive
    f.period_marker(1, "PT00M00.00S", "end")
    return f


def names(actions: list[pbp.Action]) -> dict[str, pbp.TeamNames]:
    return pbp.game_names(actions, SIDE_OF, BOX)


def test_clock_and_elapsed() -> None:
    assert pbp.parse_clock("PT11M41.50S") == 701.5
    assert pbp.period_start(5) == 2880 and pbp.period_start(6) == 3180
    with pytest.raises(Exception, match="clock"):
        pbp.parse_clock("11:41")


def test_inferred_stints_points_and_possessions() -> None:
    acts = one_period_game().parsed()
    res = pbp.build_stints(acts, SIDE_OF, ROSTER, names(acts))
    assert res.lineup_source == "pbp"
    assert [(s.start_sec, s.end_sec) for s in res.stints] == [(0, 360), (360, 720)]
    first, second = res.stints
    assert first.home == frozenset(H) and first.away == frozenset(V)
    assert second.home == frozenset({11, 13, 14, 15, BENCH_H})
    assert (first.pts, second.pts) == ({"h": 2, "v": 3}, {"h": 0, "v": 1})
    assert res.final_score == {"h": 2, "v": 4}
    assert first.oreb == {"h": 0, "v": 1}  # rebound after own miss
    assert second.oreb == {"h": 0, "v": 0}  # defensive rebound of a missed final FT
    assert second.tov == {"h": 1, "v": 0} and second.fta == {"h": 0, "v": 2}
    # home 1 FGA; away 2 FGA - 1 OREB: (1 + 1) / 2
    assert first.possessions() == 1.0


def test_silent_starter_needs_rotation() -> None:
    acts = one_period_game(bench_h_silent=True).parsed()
    with pytest.raises(pbp.StintError, match="4 starters"):
        pbp.build_stints(acts, SIDE_OF, ROSTER, names(acts))
    shifts = [pbp.RotationShift(HOME, p, 0, 720) for p in (11, 13, 14, 15)]
    shifts += [pbp.RotationShift(HOME, 12, 0, 360), pbp.RotationShift(HOME, 16, 360, 720)]
    shifts += [pbp.RotationShift(AWAY, p, 0, 720) for p in V]
    res = pbp.build_stints(acts, SIDE_OF, ROSTER, names(acts), shifts=shifts)
    assert res.lineup_source == "rotation"
    assert res.stints[0].home == frozenset(H)


def test_contradictory_substitution_is_rejected() -> None:
    f = one_period_game()
    f.add(
        1,
        "PT02M00.00S",
        "h",
        12,
        "Substitution",
        description=f"SUB: {NAMES[11]} FOR {NAMES[12]}",
    )  # fmt: skip  (12 already left; 11 already on)
    acts = f.parsed()
    with pytest.raises(pbp.StintError, match="contradicts"):
        pbp.build_stints(acts, SIDE_OF, ROSTER, names(acts))


def test_ambiguous_names_do_not_resolve() -> None:
    tn = pbp.TeamNames()
    tn.add("Smith", 1)
    tn.add("Smith", 2)
    tn.add("J. Smith", 1)
    assert tn.resolve("Smith") is None
    assert tn.resolve("j smith") == 1
    assert pbp.norm_name("Dëmin Jr.") == "demin jr"


def test_suffix_and_abbreviated_first_names_resolve_against_box() -> None:
    tn = pbp.TeamNames()
    for pid, first, last in [
        (1, "Jimmy", "Butler III"),
        (2, "Shelden", "Williams"),
        (3, "Marcus", "Williams"),
        (4, "Armon", "Johnson"),
        (5, "Amir", "Johnson"),
    ]:
        tn.add_person(pid, first, last)
    assert tn.resolve("Butler") == 1
    assert tn.resolve("Shel. Williams") == 2
    assert tn.resolve("Ar. Johnson") == 4
    assert tn.resolve("Williams") is None  # two Williamses: stays unresolved
    assert tn.resolve("A. Johnson") is None  # prefix fits both


def test_rotation_parse_converts_tenths() -> None:
    doc = {
        "resultSets": [
            {
                "name": "HomeTeam",
                "headers": ["TEAM_ID", "PERSON_ID", "IN_TIME_REAL", "OUT_TIME_REAL"],
                "rowSet": [[HOME, 11, 0.0, 7200.0]],
            }
        ]
    }
    assert pbp.parse_rotation(doc) == [pbp.RotationShift(HOME, 11, 0.0, 720.0)]
