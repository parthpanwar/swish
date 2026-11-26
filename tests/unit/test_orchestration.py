from __future__ import annotations

from datetime import date, datetime

from dagster import build_schedule_context

from swish.orchestration import definitions as d


def test_definitions_load_and_partitions_cover_backfill() -> None:
    d.defs.resolve_all_job_defs()
    keys = d.season_partitions(date(2026, 11, 26)).get_partition_keys()
    assert keys[0] == "2010" and keys[-1] == "2026"
    # Before October the season in progress is still the one that started last year.
    assert d.season_partitions(date(2027, 6, 1)).get_partition_keys()[-1] == "2026"


def test_daily_schedule_targets_current_season() -> None:
    ctx = build_schedule_context(scheduled_execution_time=datetime(2026, 11, 26, 9, 30))
    req = d.daily_season_schedule(ctx)
    assert req.partition_key == "2026" and req.run_key == "2026-11-26"
