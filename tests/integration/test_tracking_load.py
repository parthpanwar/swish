"""Coverage masking end to end (synthetic data, not real stats)."""

from __future__ import annotations

import pandas as pd
import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from swish.db.models.ref import PlayerIdMap, Source
from swish.db.models.tracking import BY_FAMILY, TABLES
from swish.ingest.sources.nba_stats import players, tracking
from tests.fakes import result_set

pytestmark = pytest.mark.db
HUSTLE = BY_FAMILY["hustle"]
BOXOUT_COLS = {c for c in HUSTLE.columns if "BOX" in c}


Ctx = tuple[Session, int, dict[str, int], dict[str, int | None]]


@pytest.fixture
def ctx(session: Session) -> Ctx:
    sid = session.scalar(select(Source.source_id).where(Source.source_key == "nba_stats"))
    assert sid is not None
    players.load(session, [players.PlayerRecord("9000001", "Synthetic One", 2010, 2026)], sid, None)
    pid = session.scalar(select(PlayerIdMap.player_id).where(PlayerIdMap.provider_key == "9000001"))
    assert pid is not None
    for yr in (2015, 2017):
        session.execute(
            text(
                "INSERT INTO ref.seasons (season_id, label) VALUES (:s, :l) ON CONFLICT DO NOTHING"
            ),
            {"s": yr, "l": f"{yr}-{(yr + 1) % 100:02d}"},
        )
    firsts: dict[str, int | None] = {
        tracking.metric_key(HUSTLE, c): (2017 if c in BOXOUT_COLS else 2015) for c in HUSTLE.columns
    }
    return session, sid, {"9000001": pid}, firsts


def frame(value: int, extra_player: bool = False) -> pd.DataFrame:
    rows = [[9000001, *[value] * len(HUSTLE.columns)]]
    if extra_player:
        rows.append([9999999, *[value] * len(HUSTLE.columns)])
    df, _ = tracking.parse(result_set("H", ["PLAYER_ID", *HUSTLE.columns], rows), HUSTLE)
    return df


def test_pre_coverage_zeros_become_null_and_later_zeros_stay(ctx: Ctx) -> None:
    session, sid, pmap, firsts = ctx
    rep = tracking.load_family(session, HUSTLE, 2015, "regular", frame(0), firsts, pmap, sid, None)
    assert set(rep.masked_metrics) == {c.lower() for c in BOXOUT_COLS}
    t = TABLES["hustle"]
    row = session.execute(select(t).where(t.c.season_id == 2015)).mappings().one()
    assert row["box_outs"] is None and row["deflections"] == 0  # real zero kept

    rep = tracking.load_family(session, HUSTLE, 2017, "regular", frame(0), firsts, pmap, sid, None)
    assert rep.masked_metrics == []
    row = session.execute(select(t).where(t.c.season_id == 2017)).mappings().one()
    assert row["box_outs"] == 0


def test_unresolved_player_reported(ctx: Ctx) -> None:
    session, sid, pmap, firsts = ctx
    rep = tracking.load_family(
        session, HUSTLE, 2017, "regular", frame(1, extra_player=True), firsts, pmap, sid, None
    )
    assert rep.unresolved_players == {"9999999"} and rep.rows.inserted == 1


def test_partial_season_sample_is_flagged_suspect(ctx: Ctx) -> None:
    session, sid, pmap, firsts = ctx
    session.execute(
        text(
            "INSERT INTO stats.player_season_stats (player_id, season_id, season_type, "
            "is_multi_team_total, gp, source_id) VALUES (:p, 2017, 'regular', false, 70, :s)"
        ),
        {"p": pmap["9000001"], "s": sid},
    )

    def doc_with_games(g: int) -> pd.DataFrame:
        head = ["PLAYER_ID", "G", *HUSTLE.columns]
        df, _ = tracking.parse(
            result_set("H", head, [[9000001, g, *[1] * len(HUSTLE.columns)]]), HUSTLE
        )
        return df

    rep = tracking.load_family(
        session, HUSTLE, 2017, "regular", doc_with_games(2), firsts, pmap, sid, None
    )
    assert rep.suspect and rep.completeness == pytest.approx(2 / 70)
    t = TABLES["hustle"]
    assert session.scalar(select(t.c.quality_flag).where(t.c.season_id == 2017)) == "suspect"

    rep = tracking.load_family(
        session, HUSTLE, 2017, "regular", doc_with_games(68), firsts, pmap, sid, None
    )
    assert not rep.suspect
    assert session.scalar(select(t.c.quality_flag).where(t.c.season_id == 2017)) == "ok"
