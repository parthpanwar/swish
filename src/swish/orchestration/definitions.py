"""Dagster assets, jobs and schedules for SWISH ingestion.

Each asset calls the same function as the matching ``swish`` CLI command, so the CLI keeps
working without Dagster (docs/01-architecture.md: "The CLI jobs work on their own"). Season
assets are partitioned by season start year; backfill 2010-2026 from the Dagster UI, and the
daily schedule refreshes the current season.

Run locally:  ``uv run dagster dev -m swish.orchestration.definitions``
"""

# No `from __future__ import annotations`: Dagster inspects the real `context` type.

from datetime import date

from dagster import (
    AssetExecutionContext,
    AssetSelection,
    Definitions,
    RunRequest,
    ScheduleEvaluationContext,
    StaticPartitionsDefinition,
    asset,
    define_asset_job,
    schedule,
)

from swish import cli

FIRST_SEASON = 2010
SCHEDULE_TZ = "America/New_York"


def season_partitions(today: date | None = None) -> StaticPartitionsDefinition:
    last = cli.default_current_season(today)
    return StaticPartitionsDefinition([str(s) for s in range(FIRST_SEASON, last + 1)])


SEASONS = season_partitions()


def _season(context: AssetExecutionContext) -> int:
    return int(context.partition_key)


# ---------------------------------------------------------------- reference data


@asset(group_name="reference", description="NBA Stats player index -> ref.players")
def players() -> None:
    cli.ingest_players(season=None, dry_run=False)


@asset(group_name="reference", deps=[players], description="Current rosters snapshot")
def rosters() -> None:
    cli.ingest_rosters(season=None)


@asset(group_name="reference", deps=[players], description="Draft history -> ref.players")
def draft() -> None:
    cli.ingest_draft()


@asset(
    group_name="finance",
    deps=[players, rosters],
    description="Cited curated data (CBA, contracts) and the salary assumption layer",
)
def curated() -> None:
    cli.curated_load()


# ---------------------------------------------------------------- season partitions


@asset(
    group_name="stats",
    partitions_def=SEASONS,
    deps=[players],
    description="Games, game logs, season box and advanced stats (regular, playoffs, play-in)",
)
def season_stats(context: AssetExecutionContext) -> None:
    s = _season(context)
    cli.ingest_seasons(first=s, last=s, playoffs=True, playin=True, force=False)


@asset(
    group_name="stats",
    partitions_def=SEASONS,
    deps=[season_stats],
    description="Tracking, hustle and shot-zone families",
)
def tracking(context: AssetExecutionContext) -> None:
    s = _season(context)
    cli.ingest_tracking(first=s, last=s, family=None, playoffs=True, force=False)


@asset(
    group_name="stats",
    partitions_def=SEASONS,
    deps=[players],
    description="Synergy play types (2012-13 on)",
)
def play_types(context: AssetExecutionContext) -> None:
    s = _season(context)
    if s >= 2012:
        cli.ingest_playtypes(first=s, last=s, playoffs=True, force=False)


@asset(
    group_name="stats",
    partitions_def=SEASONS,
    deps=[players],
    description="Season defensive matchups (2016-17 on; 2016-17 partial)",
)
def defensive_matchups(context: AssetExecutionContext) -> None:
    s = _season(context)
    if s >= 2016:
        cli.ingest_matchups(first=s, last=s, playoffs=True, force=False)


@asset(
    group_name="stats",
    partitions_def=SEASONS,
    deps=[season_stats],
    description="Play-by-play events and lineup stints",
)
def play_by_play(context: AssetExecutionContext) -> None:
    s = _season(context)
    cli.ingest_pbp(
        first=s, last=s, playoffs=True, playin=True, limit=None, oldest_first=False, game=None
    )


# ---------------------------------------------------------------- models (current season)


@asset(group_name="reference", description="Current season's schedule and conferences")
def schedule_and_standings() -> None:
    season = cli.default_current_season()
    cli.ingest_schedule(season=season)
    cli.ingest_standings(first=season, last=season)


@asset(
    group_name="models",
    deps=[curated],
    description="Contract surplus (rebuilt after every ledger reload, which deletes it)",
)
def contract_surplus() -> None:
    season = cli.default_current_season()
    cli.ml_surplus(contract_season=season, from_season=season)


@asset(
    group_name="models",
    deps=[rosters, schedule_and_standings],
    description="Season Monte Carlo (10k runs) with the 2027 lottery; simulated numbers",
)
def season_simulation() -> None:
    cli.sim_season(season=cli.default_current_season(), iters=10_000, seed=0)


# ---------------------------------------------------------------- jobs and schedules

reference_job = define_asset_job(
    "daily_reference", selection=AssetSelection.assets(players, rosters, curated)
)
models_job = define_asset_job(
    "daily_models",
    selection=AssetSelection.assets(schedule_and_standings, contract_surplus, season_simulation),
)
season_job = define_asset_job(
    "season_refresh",
    selection=AssetSelection.assets(
        season_stats, tracking, play_types, defensive_matchups, play_by_play
    ),
)


@schedule(job=reference_job, cron_schedule="0 9 * * *", execution_timezone=SCHEDULE_TZ)
def daily_reference_schedule(context: ScheduleEvaluationContext) -> RunRequest:
    return RunRequest(run_key=context.scheduled_execution_time.date().isoformat())


@schedule(job=season_job, cron_schedule="30 9 * * *", execution_timezone=SCHEDULE_TZ)
def daily_season_schedule(context: ScheduleEvaluationContext) -> RunRequest:
    """Refresh the season in progress each morning, after the previous night's games."""
    day = context.scheduled_execution_time.date()
    return RunRequest(run_key=day.isoformat(), partition_key=str(cli.default_current_season(day)))


@schedule(job=models_job, cron_schedule="0 11 * * *", execution_timezone=SCHEDULE_TZ)
def daily_models_schedule(context: ScheduleEvaluationContext) -> RunRequest:
    """After the reference and season refreshes: schedule, surplus, simulation."""
    return RunRequest(run_key=context.scheduled_execution_time.date().isoformat())


defs = Definitions(
    assets=[
        players, rosters, draft, curated, season_stats, tracking, play_types,
        defensive_matchups, play_by_play, schedule_and_standings, contract_surplus,
        season_simulation,
    ],
    jobs=[reference_job, season_job, models_job],
    schedules=[daily_reference_schedule, daily_season_schedule, daily_models_schedule],
)  # fmt: skip
