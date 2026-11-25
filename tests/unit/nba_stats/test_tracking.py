"""Tracking loader tests on synthetic, response-shaped payloads (not real data)."""

from typing import Any

import pytest

from swish.db.models.tracking import BY_FAMILY, FAMILIES, TABLES
from swish.ingest.errors import SchemaDriftError
from swish.ingest.fingerprint import request_fingerprint
from swish.ingest.sources.nba_stats import coverage, tracking
from tests.fakes import result_set

HUSTLE = BY_FAMILY["hustle"]


def hustle_doc(extra: list[str] | None = None) -> dict[str, Any]:
    head = [
        "PLAYER_ID",
        "PLAYER_NAME",
        "TEAM_ID",
        "AGE",
        "G",
        "MIN",
        *HUSTLE.columns,
        *(extra or []),
    ]
    row = [
        9000001,
        "Synthetic",
        1,
        25.0,
        70,
        2000.0,
        *[0] * len(HUSTLE.columns),
        *[1] * len(extra or []),
    ]
    return result_set("HustleStatsPlayer", head, [row])


def test_every_family_has_a_probe_target_and_table() -> None:
    probe_families = {t.family for t in coverage.default_targets()}
    for spec in FAMILIES:
        assert spec.family in probe_families
        assert set(TABLES[spec.family].c.keys()) >= {c.lower() for c in spec.columns}


def test_requests_match_probe_so_cache_is_reused() -> None:
    req = tracking.request("tracking_drives", 2015, "regular", finalized=True)
    probe = tracking.target("tracking_drives").request(2015, "regular")
    assert request_fingerprint("nba_stats", req.endpoint, req.params) == request_fingerprint(
        "nba_stats", probe.endpoint, probe.params
    )
    assert req.reuse_cache


def test_parse_reports_unexpected_columns_and_ignores_context() -> None:
    _, extra = tracking.parse(hustle_doc(["NEW_METRIC"]), HUSTLE)
    assert extra == ["NEW_METRIC"]
    _, none = tracking.parse(hustle_doc(), HUSTLE)
    assert none == []


def test_parse_missing_expected_column_is_drift() -> None:
    doc = result_set("X", ["PLAYER_ID", "DEFLECTIONS"], [[1, 2]])
    with pytest.raises(SchemaDriftError):
        tracking.parse(doc, HUSTLE)


def test_family_first_season_is_earliest_metric() -> None:
    firsts = {tracking.metric_key(HUSTLE, "DEFLECTIONS"): 2015,
              tracking.metric_key(HUSTLE, "BOX_OUTS"): 2017}  # fmt: skip
    assert tracking.family_first_season(HUSTLE, firsts) == 2015
    assert tracking.family_first_season(HUSTLE, {}) is None
