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


def test_models_job_runs_surplus_after_ledger_reload() -> None:
    job = d.defs.resolve_job_def("daily_models")
    assert {n.name for n in job.graph.node_defs} >= {"contract_surplus", "season_simulation"}
    # contract_surplus must depend on curated (a ledger reload deletes surplus rows)
    deps = {k.to_user_string() for k in d.contract_surplus.asset_deps[d.contract_surplus.key]}
    assert "curated" in deps
    ctx = build_schedule_context(scheduled_execution_time=datetime(2026, 11, 27, 11, 0))
    assert d.daily_models_schedule(ctx).run_key == "2026-11-27"
