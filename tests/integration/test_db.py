from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, create_engine, func, select, text
from sqlalchemy.dialects.postgresql import Range
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from swish.db.models import Base
from swish.db.models.raw_meta import IngestionRun, RawPayload
from swish.db.models.ref import Franchise, MetricCoverage, Player, PlayerIdMap, Source, Team
from swish.ingest.framework import IngestionContext, SqlRunRecorder
from swish.ingest.policy import SourcePolicy
from swish.ingest.rawstore import RawStore
from swish.ingest.sources.nba_stats import coverage, players
from swish.ingest.transport import RequestSpec
from tests.fakes import FakeClock, ScriptedTransport, ok
from tests.integration.conftest import alembic_config, reset

pytestmark = pytest.mark.db


def nba_source_id(s: Session) -> int:
    sid = s.scalar(select(Source.source_id).where(Source.source_key == "nba_stats"))
    assert sid is not None
    return sid


def test_models_match_migrations(engine: Engine) -> None:
    with engine.connect() as conn:
        ctx = MigrationContext.configure(
            conn, opts={"include_schemas": True, "include_name": _only_ours}
        )
        diffs = compare_metadata(ctx, Base.metadata)
    assert diffs == []


def _only_ours(name: str | None, type_: str, parent: object) -> bool:
    schemas = ("ref", "raw_meta", "stats", "finance", "assets", "features", "ml", "sim")
    return name in schemas if type_ == "schema" else True


def test_downgrade_and_upgrade_roundtrip(db_url: str) -> None:
    cfg = alembic_config(db_url)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    eng = create_engine(db_url)
    with eng.connect() as c:
        assert c.scalar(text("SELECT count(*) FROM ref.sources")) == 5
    eng.dispose()


def test_players_load_is_idempotent_and_tracks_updates(session: Session) -> None:
    sid = nba_source_id(session)
    recs = [
        players.PlayerRecord("9000001", "Alpha Tëst", 2015, 2026),
        players.PlayerRecord("9000002", "Beta Test", 1998, 2003),
    ]
    assert players.load(session, recs, sid, None) == players.LoadStats(2, 0, 0)
    assert players.load(session, recs, sid, None) == players.LoadStats(0, 0, 2)
    recs[0] = players.PlayerRecord("9000001", "Alpha Test", 2015, 2027)
    assert players.load(session, recs, sid, None) == players.LoadStats(0, 1, 1)
    pid = session.scalar(select(PlayerIdMap.player_id).where(PlayerIdMap.provider_key == "9000001"))
    p = session.get_one(Player, pid)
    assert (p.full_name, p.name_normalized, p.to_year) == ("Alpha Test", "alpha test", 2027)
    assert session.scalar(select(func.count()).select_from(Player)) == 2


def test_provider_key_cannot_map_to_two_players(session: Session) -> None:
    sid = nba_source_id(session)
    players.load(session, [players.PlayerRecord("9000003", "Gamma Test", 2020, 2021)], sid, None)
    other = Player(full_name="Other", name_normalized="other", source_id=sid)
    session.add(other)
    session.flush()
    session.add(
        PlayerIdMap(
            player_id=other.player_id,
            provider="nba_stats",
            provider_key="9000003",
            match_method="manual",
            match_confidence=1,
        )
    )
    with pytest.raises(IntegrityError):
        session.flush()


def test_team_eras_cannot_overlap(session: Session) -> None:
    sid = nba_source_id(session)
    f = Franchise(canonical_name="Test Franchise")
    session.add(f)
    session.flush()

    def era(name: str, first: int, last: int) -> Team:
        return Team(
            franchise_id=f.franchise_id,
            name=name,
            abbreviation=name[:3].upper(),
            first_season_id=first,
            last_season_id=last,
            valid_during=Range(date(first, 7, 1), date(last + 1, 7, 1)),
            source_id=sid,
        )

    session.add_all([era("Ones", 2000, 2009), era("Twos", 2010, 2026)])
    session.flush()  # adjacent half-open ranges are fine
    session.add(era("Threes", 2005, 2005))
    with pytest.raises(IntegrityError):
        session.flush()


def test_quality_flag_is_constrained(session: Session) -> None:
    sid = nba_source_id(session)
    session.add(Player(full_name="X", name_normalized="x", source_id=sid, quality_flag="great"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_coverage_write_and_summary(session: Session) -> None:
    sid = nba_source_id(session)
    recs = [
        coverage.CoverageRecord(
            "nba_stats.tracking_drives.drives", "tracking_drives", s, "regular", n, nn
        )
        for s, n, nn in [(2012, 0, 0), (2013, 450, 450), (2014, 460, 459)]
    ]
    coverage.write_coverage(session, recs, sid, None)
    coverage.write_coverage(session, recs, sid, None)  # upsert, not duplicate
    assert session.scalar(select(func.count()).select_from(MetricCoverage)) == 3
    row = session.execute(
        text(
            "SELECT first_season_id, last_season_id, seasons_with_data FROM "
            "ref.metric_coverage_summary WHERE metric_key = 'nba_stats.tracking_drives.drives'"
        )
    ).one()
    assert tuple(row) == (2013, 2014, 2)


def test_sql_run_recorder_writes_run_and_payload(engine: Engine, tmp_path: Path) -> None:
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    policy = SourcePolicy(source_key="nba_stats", status="approved", allowed_to_cache_raw=True)
    clock = FakeClock()
    ctx = IngestionContext.build(
        policy,
        ScriptedTransport(ok({"resultSets": []})),
        RawStore(tmp_path),
        SqlRunRecorder(sessions),
        sleep=clock.sleep,
        clock=clock,
    )
    with ctx.run("test_job", "p", {"k": 1}) as h:
        h.fetch(RequestSpec("leaguedashplayerstats", {"Season": "2025-26"}, partition="p"))
        run_id = h.run_id
    with sessions.begin() as s:
        run = s.get_one(IngestionRun, run_id)
        assert run.status == "success" and run.n_requests == 1 and run.finished_at is not None
        payload = s.scalars(select(RawPayload).where(RawPayload.run_id == run_id)).one()
        assert payload.storage_path and payload.schema_hash and payload.http_status == 200
        s.delete(payload)
        s.flush()
        s.delete(run)


def test_reset_helper_is_safe_to_rerun(db_url: str) -> None:
    eng = create_engine(db_url)
    reset(eng)
    command.upgrade(alembic_config(db_url), "head")
    eng.dispose()


def test_coverage_write_handles_more_rows_than_one_statement_allows(session: Session) -> None:
    # 9,000 rows x 8 columns = 72,000 parameters: above Postgres's 65,535 per-statement cap.
    sid = nba_source_id(session)
    recs = [
        coverage.CoverageRecord(f"nba_stats.bulk.m{i}", "bulk", 2000 + i % 30, "regular", 10, 9)
        for i in range(9000)
    ]
    coverage.write_coverage(session, recs, sid, None)
    n = session.scalar(
        select(func.count())
        .select_from(MetricCoverage)
        .where(MetricCoverage.metric_key.like("nba_stats.bulk.%"))
    )
    assert n == 9000


def test_summary_ignores_zero_filled_seasons_and_replace_drops_stale(session: Session) -> None:
    sid = nba_source_id(session)
    key = "nba_stats.tracking_catchshoot.catch_shoot_fga"
    recs = [
        coverage.CoverageRecord(key, "tracking_catchshoot", 2010, "regular", 452, 452, 0),
        coverage.CoverageRecord(key, "tracking_catchshoot", 2013, "regular", 482, 482, 464),
    ]
    stale = coverage.CoverageRecord(
        "nba_stats.tracking_catchshoot.gp", "tracking_catchshoot", 2010, "regular", 452, 452, 452
    )
    coverage.write_coverage(session, [*recs, stale], sid, None)
    coverage.write_coverage(session, recs, sid, None, replace_families=True)
    first = session.scalar(
        text("SELECT first_season_id FROM ref.metric_coverage_summary WHERE metric_key = :k"),
        {"k": key},
    )
    assert first == 2013
    gone = session.scalar(
        select(func.count())
        .select_from(MetricCoverage)
        .where(MetricCoverage.metric_key == "nba_stats.tracking_catchshoot.gp")
    )
    assert gone == 0
