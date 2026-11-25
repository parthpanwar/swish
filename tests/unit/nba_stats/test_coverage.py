from pathlib import Path

import pandas as pd

from swish.ingest.framework import IngestionContext, InMemoryRunRecorder
from swish.ingest.policy import SourcePolicy
from swish.ingest.rawstore import RawStore
from swish.ingest.sources.nba_stats import coverage
from swish.ingest.transport import RequestSpec, TransportResponse
from tests.fakes import FakeClock, ScriptedTransport, ok, result_set


def test_summarize_skips_ids_and_ranks() -> None:
    df = pd.DataFrame(
        {"PLAYER_ID": [1, 2], "PLAYER_NAME": ["a", "b"], "DRIVES": [3, None], "DRIVES_RANK": [1, 2]}
    )
    recs = coverage.summarize(df, "tracking_drives", 2013, "regular")
    assert [r.metric_key for r in recs] == ["nba_stats.tracking_drives.drives"]
    assert recs[0].n_rows == 2 and recs[0].n_nonnull == 1 and recs[0].pct_nonnull == 0.5


def test_targets_build_valid_requests() -> None:
    targets = coverage.default_targets()
    families = [t.family for t in targets]
    assert len(families) == len(set(families)) == 16
    for t in targets:
        spec = t.request(2013, "regular")
        assert spec.params["Season"] == "2013-14"
        assert spec.params["SeasonType"] == "Regular Season"
    tracking = next(t for t in targets if t.family == "tracking_drives").request(2013, "regular")
    assert tracking.params["PlayerOrTeam"] == "Player"
    assert tracking.params["PtMeasureType"] == "Drives"


def test_probe_records_empty_seasons_and_skips_failures(
    approved_policy: SourcePolicy, raw_root: Path
) -> None:
    def respond(spec: RequestSpec) -> TransportResponse:
        if spec.params["Season"] == "2012-13":  # before tracking existed: empty row set
            return ok(result_set("LeagueDashPtStats", ["PLAYER_ID", "DRIVES"], []))
        if spec.params["Season"] == "2014-15":
            return TransportResponse(400, b"", None)
        return ok(result_set("LeagueDashPtStats", ["PLAYER_ID", "DRIVES"], [[1, 4.0], [2, 6.0]]))

    clock = FakeClock()
    ctx = IngestionContext.build(
        approved_policy, ScriptedTransport(respond), RawStore(raw_root), InMemoryRunRecorder(),
        sleep=clock.sleep, clock=clock,
    )  # fmt: skip
    target = next(t for t in coverage.default_targets() if t.family == "tracking_drives")
    with ctx.run("probe") as h:
        result = coverage.probe(h, [target], [2012, 2013, 2014])
    by_season = {r.season_id: r for r in result.records}
    assert by_season[2012].n_rows == 0
    assert by_season[2013].n_nonnull == 2
    assert 2014 not in by_season
    assert result.errors[0][:2] == ("tracking_drives", 2014)


def test_replay_rebuilds_records_from_raw_store(raw_root: Path) -> None:
    import json

    from swish.ingest.fingerprint import request_fingerprint

    target = next(t for t in coverage.default_targets() if t.family == "hustle")
    spec = target.request(2016, "regular")
    store = RawStore(raw_root)
    doc = result_set("HustleStatsPlayer", ["PLAYER_ID", "DEFLECTIONS"], [[1, 3], [2, None]])
    ref = store.put("nba_stats", spec.endpoint, spec.partition, json.dumps(doc).encode())
    fp = request_fingerprint("nba_stats", spec.endpoint, spec.params)

    index = coverage.request_index([target], [2015, 2016], ("regular",))
    result = coverage.replay([(fp, str(ref.path))], store, index)
    assert [(r.metric_key, r.season_id, r.n_nonnull) for r in result.records] == [
        ("nba_stats.hustle.deflections", 2016, 1)
    ]


def test_replay_rejects_unknown_payload(raw_root: Path) -> None:
    import pytest

    store = RawStore(raw_root)
    ref = store.put("nba_stats", "x", "p", b"{}")
    with pytest.raises(LookupError):
        coverage.replay([("deadbeef", str(ref.path))], store, {})


def test_zero_filled_seasons_are_not_informative() -> None:
    # Before tracking existed, the endpoint returns 0 for counts and null for percentages.
    df = pd.DataFrame(
        {"PLAYER_ID": [1, 2], "GP": [70, 60], "CATCH_SHOOT_FGA": [0, 0],
         "CATCH_SHOOT_FG_PCT": [None, None]}
    )  # fmt: skip
    recs = {r.metric_key: r for r in coverage.summarize(df, "tracking_catchshoot", 2010, "regular")}
    fga = recs["nba_stats.tracking_catchshoot.catch_shoot_fga"]
    assert (fga.n_nonnull, fga.n_nonzero) == (2, 0)
    assert "nba_stats.tracking_catchshoot.gp" not in recs  # context column, not a tracking metric


def test_context_columns_kept_for_box_family() -> None:
    df = pd.DataFrame({"PLAYER_ID": [1], "GP": [70], "MIN": [2000.0]})
    keys = {r.metric_key for r in coverage.summarize(df, "player_base", 2010, "regular")}
    assert keys == {"nba_stats.player_base.gp", "nba_stats.player_base.min"}
