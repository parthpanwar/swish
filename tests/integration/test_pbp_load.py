"""Play-by-play, stints, play types and matchups end to end (synthetic data, not real stats)."""

from __future__ import annotations

import pandas as pd
import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from swish.db.models.matchups import DefensiveMatchup, PlayerPlayType
from swish.db.models.pbp import LineupStint, PbpEvent
from swish.db.models.ref import PlayerIdMap, Source
from swish.ingest.sources.nba_stats import players, playtypes
from swish.ingest.sources.nba_stats.pbp_load import game_context, load_game
from swish.ingest.sources.nba_stats.season import _maps
from tests.unit.nba_stats.test_pbp import AWAY, BENCH_H, BENCH_V, HOME, NAMES, one_period_game

pytestmark = pytest.mark.db
GAME = "0029900001"


@pytest.fixture
def seeded(session: Session) -> tuple[Session, int]:
    sid = session.scalar(select(Source.source_id).where(Source.source_key == "nba_stats"))
    assert sid is not None
    recs = [players.PlayerRecord(str(p), f"First {n}", 2020, 2026) for p, n in NAMES.items()]
    players.load(session, recs, sid, None)
    session.execute(
        text(
            "INSERT INTO ref.seasons (season_id, label) VALUES (2099, '2099-00') "
            "ON CONFLICT DO NOTHING"
        )
    )
    fids = {}
    for team in (HOME, AWAY):
        fids[team] = session.execute(
            text(
                "INSERT INTO ref.franchises (nba_team_id, canonical_name) VALUES (:t, :n) "
                "RETURNING franchise_id"
            ),
            {"t": team, "n": f"Synthetic {team}"},
        ).scalar_one()
    session.execute(
        text(
            "INSERT INTO stats.games (game_id, season_id, season_type, game_date, "
            "home_franchise_id, away_franchise_id, home_pts, away_pts, source_id) "
            "VALUES (:g, 2099, 'regular', '2099-11-01', :h, :a, 2, 4, :s)"
        ),
        {"g": GAME, "h": fids[HOME], "a": fids[AWAY], "s": sid},
    )
    for team, home, pts in ((HOME, True, 2), (AWAY, False, 4)):
        session.execute(
            text(
                "INSERT INTO stats.team_game_logs (game_id, franchise_id, is_home, won, pts, "
                "source_id) VALUES (:g, :f, :h, :w, :p, :s)"
            ),
            {"g": GAME, "f": fids[team], "h": home, "w": not home, "p": pts, "s": sid},
        )
    pmap = {
        k: v
        for k, v in session.execute(
            select(PlayerIdMap.provider_key, PlayerIdMap.player_id).where(
                PlayerIdMap.provider == "nba_stats"
            )
        )
    }
    for person in NAMES:
        team = HOME if person < 20 else AWAY
        session.execute(
            text(
                "INSERT INTO stats.player_game_logs (game_id, player_id, franchise_id, pts, "
                "source_id) VALUES (:g, :p, :f, 0, :s)"
            ),
            {"g": GAME, "p": pmap[str(person)], "f": fids[team], "s": sid},
        )
    return session, sid


def test_game_loads_events_and_two_sided_stints(seeded: tuple[Session, int]) -> None:
    session, sid = seeded
    acts = one_period_game().parsed()
    ctx = game_context(session, GAME, acts)
    assert ctx is not None and {BENCH_H} <= ctx.roster["h"] and {BENCH_V} <= ctx.roster["v"]
    pmap, fmap = _maps(session)

    def no_rotation() -> list:  # type: ignore[type-arg]
        raise AssertionError("inference should succeed without gamerotation")

    prov = {"source_id": sid, "ingestion_run_id": None, "quality_flag": "ok"}
    rep = load_game(session, ctx, acts, no_rotation, pmap, fmap, prov)
    assert rep.ok and rep.lineup_source == "pbp" and rep.stints == 2
    assert session.query(PbpEvent).filter_by(game_id=GAME).count() == len(acts)
    stints = session.scalars(select(LineupStint).where(LineupStint.game_id == GAME)).all()
    assert len(stints) == 4  # two stints, one row per team
    home = {s.stint_id: s for s in stints if s.franchise_id == ctx.home_franchise}
    away = {s.stint_id: s for s in stints if s.franchise_id == ctx.away_franchise}
    assert home[1].pts_for == away[1].pts_against == 2
    assert home[1].player_ids == away[1].opp_player_ids
    assert sum(s.pts_for for s in home.values()) == 2
    # Reloading replaces rather than duplicates.
    load_game(session, ctx, acts, no_rotation, pmap, fmap, prov)
    assert session.query(LineupStint).filter_by(game_id=GAME).count() == 4


def test_score_mismatch_marks_stints_suspect(seeded: tuple[Session, int]) -> None:
    session, sid = seeded
    session.execute(text("UPDATE stats.team_game_logs SET pts = 99 WHERE is_home"))
    acts = one_period_game().parsed()
    ctx = game_context(session, GAME, acts)
    assert ctx is not None
    pmap, fmap = _maps(session)
    prov = {"source_id": sid, "ingestion_run_id": None, "quality_flag": "ok"}
    rep = load_game(session, ctx, acts, list, pmap, fmap, prov)
    assert rep.score_matches_box is False and not rep.ok
    flags = set(
        session.scalars(select(LineupStint.quality_flag).where(LineupStint.game_id == GAME))
    )
    assert flags == {"suspect"}


def test_play_types_and_matchups_load(seeded: tuple[Session, int]) -> None:
    session, sid = seeded
    pmap, fmap = _maps(session)
    pt_df = pd.DataFrame(
        [{"PLAYER_ID": 11, "TEAM_ID": HOME, "PLAY_TYPE": "Isolation", "TYPE_GROUPING": "Offensive",
          **{k: 1 for k in playtypes.PLAY_TYPE_METRICS}},
         {"PLAYER_ID": 777, "TEAM_ID": HOME, "PLAY_TYPE": "Isolation", "TYPE_GROUPING": "Offensive",
          **{k: 1 for k in playtypes.PLAY_TYPE_METRICS}}]
    )  # fmt: skip
    rep = playtypes.load_play_types(
        session, pt_df, 2099, "regular", "Isolation", "offensive", pmap, fmap, sid, None
    )
    assert rep.rows.inserted == 1 and rep.unresolved_players == {"777"}
    assert session.query(PlayerPlayType).count() >= 1

    mu = pd.DataFrame(
        [{"OFF_PLAYER_ID": 11, "DEF_PLAYER_ID": 21, **{k: 2 for k in playtypes.MATCHUP_METRICS}}]
    )
    rep = playtypes.load_matchups(session, mu, 2099, "regular", pmap, sid, None, partial=True)
    assert rep.rows.inserted == 1
    row = session.scalars(select(DefensiveMatchup).where(DefensiveMatchup.season_id == 2099)).one()
    assert row.quality_flag == "suspect" and row.matchup_sec == 2
    assert playtypes.matchups_partial("regular", True, 3515)
    assert not playtypes.matchups_partial("regular", False, 3515)  # season in progress
