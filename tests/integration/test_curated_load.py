"""Curated loads against the database (synthetic contracts, real cap parameters file)."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from swish.db.models.finance import ContractYear, PlayerContract
from swish.db.models.ref import Franchise, Source
from swish.ingest.sources.curated import cba, contracts
from swish.ingest.sources.curated.common import blocking
from swish.ingest.sources.nba_stats import players
from tests.unit.curated.test_contracts import ledger, row

pytestmark = pytest.mark.db
REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def seeded(session: Session) -> tuple[Session, int]:
    nba = session.scalar(select(Source.source_id).where(Source.source_key == "nba_stats"))
    curated = session.scalar(select(Source.source_id).where(Source.source_key == "curated"))
    assert nba and curated
    players.load(session, [players.PlayerRecord("9000001", "Synthetic One", 2020, 2026)], nba, None)
    session.add(Franchise(nba_team_id=1610612737, canonical_name="Test Franchise"))
    params, issues = cba.parse(REPO / "data/curated/cba/parameters.yaml")
    assert not blocking(issues)
    cba.load(session, params)
    session.flush()
    return session, curated


def test_cba_view_pivots_parameters(seeded: tuple[Session, int]) -> None:
    session, _ = seeded
    cap, official = session.execute(
        text("SELECT salary_cap, all_official FROM finance.cba_seasons WHERE season_id = 2026")
    ).one()
    assert cap == 164961000 and official is False  # 2026-27 BAE is from a secondary source


def test_contract_load_replaces_previous(seeded: tuple[Session, int], tmp_path: Path) -> None:
    session, curated = seeded
    recs, issues = contracts.read(ledger(tmp_path, row(), row(season="2026-27")))
    assert not issues and not contracts.validate_against_db(session, recs)
    assert contracts.load(session, recs, curated, None) == (1, 2)
    recs2, _ = contracts.read(ledger(tmp_path, row(key="k2")))
    contracts.load(session, recs2, curated, None)
    assert session.scalar(select(func.count()).select_from(PlayerContract)) == 1
    assert session.scalar(select(func.count()).select_from(ContractYear)) == 1


def test_db_checks(seeded: tuple[Session, int], tmp_path: Path) -> None:
    session, _ = seeded
    recs, _ = contracts.read(
        ledger(
            tmp_path,
            row(nba_person_id="12345"),
            row(key="k2", cap_hit="999999999"),
            row(key="k3", cap_hit="60000000"),
        )
    )
    msgs = [(i.severity, i.message) for i in contracts.validate_against_db(session, recs)]
    assert ("block", "NBA person id 12345 not in ref.players") in msgs
    assert ("block", "cap hit exceeds the whole salary cap") in msgs
    assert ("flag", "cap hit above 35% of the cap") in msgs
    assert any(m.startswith("player also has contract") for _, m in msgs)


def test_declined_option_season_does_not_overlap_new_contract(
    seeded: tuple[Session, int], tmp_path: Path
) -> None:
    """A player who declines an option and re-signs has two contracts listed for that season;
    the declined season is never paid, so it is not flagged as an overlap."""
    session, _ = seeded
    recs, _ = contracts.read(
        ledger(
            tmp_path,
            row(
                option_type="player",
                option_decision="declined",
                base_salary="",
                salary_precision="",
                cap_hit="",
            ),
            row(key="k2", signed_date="2026-07-06"),
        )
    )
    msgs = [i.message for i in contracts.validate_against_db(session, recs)]
    assert not any(m.startswith("player also has contract") for m in msgs)
