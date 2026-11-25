"""Load a tiny synthetic season end to end (synthetic, response-shaped data; not real stats)."""

from __future__ import annotations

from typing import Any

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from swish.db.models.ref import Source, Team
from swish.db.models.stats import ADVANCED_COLUMNS, BOX_COLUMNS, PlayerSeasonStats
from swish.ingest.sources.nba_stats import players, season
from swish.quality.season_checks import run_season_checks
from tests.fakes import result_set

pytestmark = pytest.mark.db
BOX = [c.upper() for c in BOX_COLUMNS]
A, B = 9100000001, 9100000002  # synthetic NBA team ids


def box(pts: int, minutes: int = 24) -> list[Any]:
    vals = {c: 0 for c in BOX}
    vals.update(MIN=minutes, FGM=pts // 2, FGA=pts, PTS=pts)
    return [vals[c] for c in BOX]


def franchise_doc() -> dict[str, Any]:
    head = ["LEAGUE_ID", "TEAM_ID", "TEAM_CITY", "TEAM_NAME", "START_YEAR", "END_YEAR", "YEARS"]
    return {
        "resultSets": [
            {
                "name": "FranchiseHistory",
                "headers": head,
                "rowSet": [
                    ["00", A, "Alpha", "Ones", 2000, 2026, 27],
                    ["00", A, "Alpha", "Ones", 2000, 2026, 27],
                    ["00", B, "Beta", "Twos", 2000, 2026, 27],
                ],
            },
            {"name": "DefunctTeams", "headers": head, "rowSet": []},
        ]
    }


def season_docs(home_pts: int = 10, name_a: str = "Alpha Ones") -> list[dict[str, Any]]:
    tl_head = [
        "GAME_ID",
        "TEAM_ID",
        "TEAM_ABBREVIATION",
        "TEAM_NAME",
        "GAME_DATE",
        "MATCHUP",
        "WL",
        *BOX,
    ]
    tl = result_set(
        "LeagueGameLog",
        tl_head,
        [
            ["0029900001", A, "AAA", name_a, "2023-10-24", "AAA vs. BBB", "W", *box(home_pts, 240)],
            ["0029900001", B, "BBB", "Beta Twos", "2023-10-24", "BBB @ AAA", "L", *box(8, 240)],
        ],
    )
    pl = result_set(
        "LeagueGameLog",
        ["GAME_ID", "TEAM_ID", "PLAYER_ID", *BOX],
        [
            ["0029900001", A, 9000001, *box(home_pts - 4)],
            ["0029900001", A, 9000002, *box(4)],
            ["0029900001", B, 9000003, *box(8)],
        ],
    )
    base_head = ["PLAYER_ID", "TEAM_COUNT", "GP", "W", "L", "AGE", *BOX]
    base = result_set(
        "LeagueDashPlayerStats",
        base_head,
        [
            [9000001, 1, 1, 1, 0, 25.0, *box(home_pts - 4)],
            [9000002, 1, 1, 1, 0, 30.0, *box(4)],
            [9000003, 1, 1, 0, 1, 22.0, *box(8)],
        ],
    )
    adv_head = ["PLAYER_ID", *[c.upper() for c in ADVANCED_COLUMNS]]
    adv = result_set(
        "LeagueDashPlayerStats",
        adv_head,
        [[p, *[None] * len(ADVANCED_COLUMNS)] for p in (9000001, 9000002, 9000003)],
    )
    return [tl, pl, base, adv]


@pytest.fixture
def loaded(session: Session) -> tuple[Session, int]:
    sid = session.scalar(select(Source.source_id).where(Source.source_key == "nba_stats"))
    assert sid is not None
    recs = [
        players.PlayerRecord(str(k), f"Synthetic {k}", 2020, 2026)
        for k in (9000001, 9000002, 9000003)
    ]
    players.load(session, recs, sid, None)
    season.load_franchises(session, franchise_doc())
    return session, sid


def test_load_season_end_to_end(loaded: tuple[Session, int]) -> None:
    session, sid = loaded
    parsed = season.parse_season(1999, "regular", *season_docs())
    rep = season.load_season(session, parsed, sid, None)
    assert (rep.games.inserted, rep.team_logs.inserted, rep.player_logs.inserted) == (1, 2, 3)
    assert rep.season_totals.inserted == 3 and rep.team_splits == 3
    assert not rep.unresolved_players and not rep.unknown_teams

    checks = {
        c.name: c for c in run_season_checks(session, 1999, "regular", 2026, set(), set(), None)
    }
    assert checks["team_points_equal_player_points"].passed
    assert checks["season_totals_equal_game_log_sums"].passed
    assert checks["games_have_two_team_logs"].passed
    assert not checks["games_per_team"].passed  # 1 game, not 82: the check works

    # Reloading identical data changes nothing.
    rep2 = season.load_season(
        session, season.parse_season(1999, "regular", *season_docs()), sid, None
    )
    assert rep2.revisions == 0 and rep2.games.inserted == 0


def test_stat_correction_is_counted_as_revision(loaded: tuple[Session, int]) -> None:
    session, sid = loaded
    season.load_season(session, season.parse_season(1999, "regular", *season_docs(10)), sid, None)
    rep = season.load_season(
        session, season.parse_season(1999, "regular", *season_docs(12)), sid, None
    )
    assert rep.revisions > 0
    splits = session.scalars(
        select(PlayerSeasonStats.pts).where(
            PlayerSeasonStats.season_id == 1999, PlayerSeasonStats.franchise_id.is_not(None)
        )
    ).all()
    assert sorted(splits) == [4, 8, 8]  # derived splits rebuilt from the corrected logs


def test_points_mismatch_fails_reconciliation(loaded: tuple[Session, int]) -> None:
    session, sid = loaded
    season.load_season(session, season.parse_season(1999, "regular", *season_docs()), sid, None)
    session.execute(text("UPDATE stats.team_game_logs SET pts = pts + 1"))
    checks = {
        c.name: c for c in run_season_checks(session, 1999, "regular", 2026, set(), set(), None)
    }
    assert not checks["team_points_equal_player_points"].passed


def test_unknown_player_is_queued(loaded: tuple[Session, int]) -> None:
    session, sid = loaded
    docs = season_docs()
    docs[1]["resultSets"][0]["rowSet"].append(["0029900001", B, 9999999, *box(0)])
    rep = season.load_season(session, season.parse_season(1999, "regular", *docs), sid, None)
    assert rep.unresolved_players == {"9999999"}
    queued = session.execute(
        text("SELECT count(*) FROM ref.id_match_queue WHERE provider_key = '9999999'")
    ).scalar_one()
    assert queued == 1


def test_team_eras_merge_and_split(loaded: tuple[Session, int]) -> None:
    session, sid = loaded
    for yr, name in [(1997, "Alpha Ones"), (1998, "Alpha Ones"), (1999, "Alpha Renamed")]:
        docs = season_docs(name_a=name)
        for d in docs[:2]:
            for row in d["resultSets"][0]["rowSet"]:
                row[0] = f"00{yr}" + row[0][6:]
        season.load_season(session, season.parse_season(yr, "regular", *docs), sid, None)
    eras = session.execute(
        select(Team.name, Team.first_season_id, Team.last_season_id)
        .where(Team.abbreviation == "AAA")
        .order_by(Team.first_season_id)
    ).all()
    assert [tuple(e) for e in eras] == [("Alpha Ones", 1997, 1998), ("Alpha Renamed", 1999, 1999)]


def test_neutral_site_game_loads(loaded: tuple[Session, int]) -> None:
    session, sid = loaded
    docs = season_docs()
    rows = docs[0]["resultSets"][0]["rowSet"]
    rows[0][5] = "AAA @ BBB"  # both listed as visitors
    season.load_season(session, season.parse_season(1999, "regular", *docs), sid, None)
    neutral, home = session.execute(
        text(
            "SELECT is_neutral_site, home_franchise_id FROM stats.games "
            "WHERE game_id = '0029900001'"
        )
    ).one()
    assert neutral is True and home is None
    checks = {
        c.name: c for c in run_season_checks(session, 1999, "regular", 2026, set(), set(), None)
    }
    assert checks["games_have_two_team_logs"].passed
    assert checks["team_points_equal_player_points"].passed
