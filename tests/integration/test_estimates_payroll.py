"""Assumption layer and payroll end to end (synthetic contracts and roster, real cap file)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from swish.db.models.assets import RosterSnapshot
from swish.db.models.ref import Franchise, Player, PlayerIdMap, Source
from swish.finance.build import build
from swish.finance.payroll import team_payroll
from swish.ingest.sources.curated import cba, contracts, minimum_scale, rookie_scale
from swish.ingest.sources.nba_stats import players
from tests.unit.curated.test_contracts import ledger, row

pytestmark = pytest.mark.db
REPO = Path(__file__).resolve().parents[2]
TEAM = 1610612737


@pytest.fixture
def seeded(session: Session, tmp_path: Path) -> Session:
    nba = session.scalar(select(Source.source_id).where(Source.source_key == "nba_stats"))
    curated = session.scalar(select(Source.source_id).where(Source.source_key == "curated"))
    assert nba and curated
    players.load(
        session,
        [
            players.PlayerRecord(k, f"Synthetic {k}", 2020, 2026)
            for k in ("9000001", "9000002", "9000003", "9000004")
        ],
        nba,
        None,
    )
    ids = dict(session.execute(select(PlayerIdMap.provider_key, PlayerIdMap.player_id)).all())
    rookie = session.get_one(Player, ids["9000002"])
    rookie.draft_year, rookie.draft_round, rookie.draft_number = 2026, 1, 6
    f = Franchise(nba_team_id=TEAM, canonical_name="Test Franchise")
    session.add(f)
    params, _ = cba.parse(REPO / "data/curated/cba/parameters.yaml")
    cba.load(session, params)
    scale, _ = rookie_scale.parse(REPO / "data/curated/cba/rookie_scale.yaml")
    rookie_scale.load(session, scale)
    min_scale, _ = minimum_scale.parse(REPO / "data/curated/cba/minimum_scale.yaml")
    minimum_scale.load(session, min_scale)
    session.flush()
    recs, issues = contracts.read(
        ledger(
            tmp_path,
            # Veteran: total $20M over two seasons, salaries not reported.
            row(
                key="vet",
                season="2026-27",
                base_salary="",
                salary_precision="",
                cap_hit="",
                reported_total_value="20000000",
            ),
            row(
                key="vet",
                season="2027-28",
                base_salary="",
                salary_precision="",
                cap_hit="",
                reported_total_value="20000000",
            ),
            # Rookie scale, pick 6 in 2026.
            row(
                key="rk",
                nba_person_id="9000002",
                contract_type="rookie_scale",
                signed_via="rookie_scale",
                signed_date="2026-07-02",
                season="2026-27",
                base_salary="",
                salary_precision="",
                cap_hit="",
            ),
            # Exact salary.
            row(key="ex", nba_person_id="9000003", season="2026-27", base_salary="5414034"),
        )
    )
    assert not [i for i in issues if i.severity == "block"]
    contracts.load(session, recs, curated, None)
    for key, status in (
        ("9000001", "standard"),
        ("9000002", "standard"),
        ("9000003", "standard"),
        ("9000004", "two_way"),
    ):
        session.add(
            RosterSnapshot(
                as_of=date(2026, 11, 26),
                player_id=ids[key],
                season_id=2026,
                franchise_id=f.franchise_id,
                roster_status=status,
                source_id=nba,
            )
        )
    session.flush()
    session.execute(
        text(
            "INSERT INTO ref.teams (franchise_id, name, abbreviation, first_season_id, "
            "last_season_id, valid_during, source_id) "
            "VALUES (:f, 'Test Franchise', 'TST', 2026, 2026, '[2026-07-01,2027-07-01)', :s)"
        ),
        {"f": f.franchise_id, "s": nba},
    )
    build(session)
    return session


def test_estimates_use_the_right_method(seeded: Session) -> None:
    rows = dict(
        seeded.execute(
            text(
                "SELECT c.contract_key || ':' || y.season_id, e.method || '=' || e.estimate_usd "
                "FROM finance.salary_estimates e "
                "JOIN finance.contract_years y USING (contract_year_id) "
                "JOIN finance.player_contracts c USING (contract_id)"
            )
        ).all()
    )
    assert rows == {
        "vet:2026": "reported_total_split=10000000",
        "vet:2027": "reported_total_split=10000000",
        "rk:2026": "rookie_scale=8787000",
        "ex:2026": "observed_exact=5414034",
    }


def test_payroll_labels_and_totals(seeded: Session) -> None:
    p = team_payroll(seeded, "TST", 2026)
    by_player = {line.player: line for line in p.lines}
    assert by_player["Synthetic 9000004"].method == "two_way_excluded"  # roster fallback
    assert p.total() == 10_000_000 + 8_787_000 + 5_414_034
    assert p.observed_total == 5_414_034
    assert p.total("low") < p.total() < p.total("high") + 1
    assert not p.missing
    assert p.thresholds["salary_cap"] == 164_961_000


def test_estimates_never_touch_the_ledger(seeded: Session) -> None:
    unknown = seeded.execute(
        text("SELECT count(*) FROM finance.contract_years WHERE base_salary IS NULL")
    ).scalar_one()
    assert unknown == 3  # still blank after building estimates


def test_payroll_skips_a_declined_option_season(seeded: Session, tmp_path: Path) -> None:
    """A declined option season must not hide the new contract that replaced it, even when the
    new contract's signing date was not reported."""
    curated = seeded.scalar(select(Source.source_id).where(Source.source_key == "curated"))
    recs, issues = contracts.read(
        ledger(
            tmp_path,
            row(
                key="old",
                nba_person_id="9000003",
                signed_date="2023-07-06",
                season="2026-27",
                base_salary="",
                salary_precision="",
                cap_hit="",
                option_type="player",
                option_decision="declined",
            ),
            row(
                key="new",
                nba_person_id="9000003",
                signed_date="",
                season="2026-27",
                base_salary="7000000",
            ),
        )
    )
    assert not [i for i in issues if i.severity == "block"]
    contracts.load(seeded, recs, curated, None)
    build(seeded)
    line = {ln.player: ln for ln in team_payroll(seeded, "TST", 2026).lines}["Synthetic 9000003"]
    assert (line.contract_key, line.estimate) == ("new", 7_000_000)
