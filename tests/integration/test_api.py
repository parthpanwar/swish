"""API end to end over synthetic data (the payroll fixture's team, roster and contracts)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from swish.api.app import app, get_session
from swish.db.models.ref import PlayerIdMap
from tests.integration.test_estimates_payroll import seeded  # noqa: F401 (fixture)

pytestmark = pytest.mark.db


@pytest.fixture
def client(seeded: Session) -> Iterator[TestClient]:  # noqa: F811
    def override() -> Iterator[Session]:
        yield seeded

    app.dependency_overrides[get_session] = override
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_teams_and_payroll_label_every_figure(client: TestClient) -> None:
    teams = client.get("/teams", params={"season": 2026}).json()
    tst = next(t for t in teams if t["abbreviation"] == "TST")
    assert tst["roster_size"] == 4 and tst["missing_salaries"] == 0

    p = client.get("/teams/tst/payroll", params={"season": 2026}).json()
    kinds = {line["player"]: line["kind"] for line in p["lines"]}
    assert kinds == {
        "Synthetic 9000001": "assumed",  # reported total split
        "Synthetic 9000002": "assumed",  # rookie scale
        "Synthetic 9000003": "observed",  # exact salary
        "Synthetic 9000004": "assumed",  # two-way, excluded from the cap
    }
    assert p["total_estimate"] == p["observed_total"] + p["assumed_total"]
    assert p["season_label"] == "2026-27"
    assert {t["name"] for t in p["thresholds"]} >= {"salary_cap", "second_apron"}
    assert "dead money (none recorded)" in p["excludes"]
    assert all(line["source_url"] for line in p["lines"] if line["kind"] == "observed")


def test_unknown_team_and_player_are_404(client: TestClient) -> None:
    assert client.get("/teams/XXX/payroll", params={"season": 2026}).status_code == 404
    assert client.get("/players/999999999").status_code == 404
    assert client.get("/players/search", params={"q": "x"}).status_code == 422


def test_player_search_and_profile(client: TestClient, seeded: Session) -> None:  # noqa: F811
    hits = client.get("/players/search", params={"q": "synthetic 9000003"}).json()
    assert [h["team"] for h in hits] == ["TST"]
    pid = seeded.scalar(select(PlayerIdMap.player_id).where(PlayerIdMap.provider_key == "9000003"))
    prof = client.get(f"/players/{pid}").json()
    assert prof["name"] == "Synthetic 9000003" and prof["team"] == "TST"
    assert prof["seasons"] == [] and prof["play_types"] == [] and prof["guarded_by"] == []


def test_trade_evaluate_rejects_bad_requests(client: TestClient) -> None:
    one = {"season": 2026, "sides": [{"team": "TST"}, {"team": "tst"}]}
    assert client.post("/trades/evaluate", json=one).status_code == 422
    unknown = {"season": 2026, "sides": [{"team": "TST"}, {"team": "ZZZ"}]}
    assert client.post("/trades/evaluate", json=unknown).status_code == 404


def test_team_picks_without_trades_are_all_own(client: TestClient) -> None:
    r = client.get("/teams/TST/picks")
    assert r.status_code == 200
    body = r.json()
    assert len(body["holds"]) == 14 and not body["owed"]  # 2027-2033, two rounds, no trades
    assert {h["status"] for h in body["holds"]} == {"own_no_trade"}
    assert client.get("/teams/ZZZ/picks").status_code == 404


def test_trade_targets_unknown_team_is_404(client: TestClient) -> None:
    assert client.get("/teams/ZZZ/targets").status_code == 404


def test_trade_impact_rejects_bad_requests(client: TestClient) -> None:
    one = {"sides": [{"team": "TST"}, {"team": "TST"}]}
    assert client.post("/trades/impact", json=one).status_code == 422
