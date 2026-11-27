"""``swish`` command line. Run ``swish --help``."""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Annotated, Any

import typer
from sqlalchemy import select, text

from swish.config import get_settings
from swish.db.engine import session_factory
from swish.db.models.ref import Source
from swish.ingest.errors import (
    BlockedError,
    CircuitOpenError,
    FetchError,
    RetryableError,
    SchemaDriftError,
    SourceNotApprovedError,
)
from swish.ingest.framework import (
    IngestionContext,
    InMemoryRunRecorder,
    RunRecorder,
    SqlPayloadCache,
    SqlRunRecorder,
)
from swish.ingest.policy import load_policy
from swish.ingest.rawstore import RawStore
from swish.seasons import PLAYIN_FIRST_SEASON, season_range

app = typer.Typer(help="SWISH data platform", no_args_is_help=True)
ingest_app = typer.Typer(help="Fetch data from approved sources", no_args_is_help=True)
app.add_typer(ingest_app, name="ingest")
curated_app = typer.Typer(help="Hand-curated, cited data in data/curated", no_args_is_help=True)
app.add_typer(curated_app, name="curated")
CURATED = Path("data/curated")


def default_current_season(today: date | None = None) -> int:
    """The season in progress (or the one just finished, before October)."""
    today = today or date.today()
    return today.year if today.month >= 10 else today.year - 1


def season_types(*, playoffs: bool, playin: bool = False) -> tuple[str, ...]:
    return ("regular",) + (("playoffs",) if playoffs else ()) + (("playin",) if playin else ())


def _context(source_key: str, dry_run: bool) -> tuple[IngestionContext, RunRecorder]:
    from swish.ingest.sources.nba_stats.transport import NbaApiTransport

    settings = get_settings()
    policy = load_policy(source_key, settings.sources_dir)
    recorder: RunRecorder = InMemoryRunRecorder() if dry_run else SqlRunRecorder(session_factory())
    cache = None if dry_run else SqlPayloadCache(session_factory())
    ctx = IngestionContext.build(
        policy, NbaApiTransport(), RawStore(settings.raw_store), recorder, cache=cache
    )
    return ctx, recorder


def _source_id(key: str) -> int:
    with session_factory().begin() as s:
        sid = s.scalar(select(Source.source_id).where(Source.source_key == key))
    if sid is None:
        raise typer.BadParameter(f"source {key} missing from ref.sources; run alembic upgrade head")
    return sid


def _guard(exc: Exception) -> None:
    if isinstance(exc, SourceNotApprovedError):
        typer.secho(str(exc), fg="yellow", err=True)
        raise typer.Exit(2) from exc
    if isinstance(exc, BlockedError | CircuitOpenError):
        typer.secho(f"Stopped: {exc}. Not retrying around a block.", fg="red", err=True)
        raise typer.Exit(3) from exc
    raise exc


@app.command()
def sources() -> None:
    """Show each source's terms-review status."""
    settings = get_settings()
    for path in sorted(settings.sources_dir.glob("*.md")):
        policy = load_policy(path.stem, settings.sources_dir)
        typer.echo(
            f"{policy.source_key:<18} {policy.status:<15} cache_raw={policy.allowed_to_cache_raw}"
            f" tool_use={policy.allowed_for_tool_use} interval={policy.min_interval_seconds}s"
        )


@ingest_app.command("probe-coverage")
def probe_coverage(
    first: Annotated[int, typer.Option(help="First season start year")] = 1996,
    last: Annotated[int | None, typer.Option(help="Last season start year")] = None,
    family: Annotated[list[str] | None, typer.Option(help="Limit to these families")] = None,
    playoffs: Annotated[bool, typer.Option(help="Also probe playoffs")] = False,
    dry_run: Annotated[bool, typer.Option(help="Don't write to Postgres")] = False,
) -> None:
    """Probe which NBA Stats metrics exist in which seasons -> ref.metric_coverage."""
    from swish.ingest.sources.nba_stats import coverage

    logging.basicConfig(level=logging.INFO)
    seasons = season_range(first, last if last is not None else default_current_season())
    targets = [t for t in coverage.default_targets() if not family or t.family in family]
    types = ("regular", "playoffs") if playoffs else ("regular",)
    n = len(targets) * len(seasons) * len(types)
    typer.echo(
        f"Probing {len(targets)} families x {len(seasons)} seasons x {len(types)} = {n} requests"
    )
    try:
        ctx, _ = _context("nba_stats", dry_run)
        with ctx.run(
            "probe_coverage",
            f"{seasons[0]}-{seasons[-1]}",
            {"families": [t.family for t in targets]},
        ) as h:
            result = coverage.probe(h, targets, seasons, types)
            if not dry_run:
                with session_factory().begin() as s:
                    coverage.write_coverage(s, result.records, _source_id("nba_stats"), h.run_id)
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(f"{len(result.records)} coverage records, {len(result.errors)} failed requests")
    for fam, season, stype, err in result.errors:
        typer.echo(f"  failed: {fam} {season} {stype}: {err}")


@ingest_app.command("replay-coverage")
def replay_coverage(
    run_id: Annotated[int, typer.Option(help="probe_coverage run whose stored payloads to replay")],
) -> None:
    """Rebuild ref.metric_coverage from a probe run's cached responses (no network)."""
    from swish.db.models.raw_meta import RawPayload
    from swish.ingest.sources.nba_stats import coverage

    settings = get_settings()
    sessions = session_factory()
    with sessions.begin() as s:
        rows = s.execute(
            select(RawPayload.request_fingerprint, RawPayload.storage_path).where(
                RawPayload.run_id == run_id, RawPayload.storage_path.is_not(None)
            )
        ).all()
    if not rows:
        raise typer.BadParameter(f"run {run_id} has no cached payloads")
    index = coverage.request_index(
        coverage.default_targets(),
        season_range(1946, default_current_season() + 1),
        ("regular", "playoffs"),
    )
    recorder = SqlRunRecorder(sessions)
    replay_run = recorder.start_run("nba_stats", "replay_coverage", None, {"source_run_id": run_id})
    try:
        result = coverage.replay(
            [(fp, str(path)) for fp, path in rows], RawStore(settings.raw_store), index
        )
        with sessions.begin() as s:
            coverage.write_coverage(
                s, result.records, _source_id("nba_stats"), replay_run, replace_families=True
            )
    except BaseException as exc:
        recorder.finish_run(replay_run, "failed", 0, 0, f"{type(exc).__name__}: {exc}")
        raise
    recorder.finish_run(replay_run, "success", 0, len(result.records), None)
    typer.echo(
        f"replayed {len(rows)} payloads -> {len(result.records)} coverage records, "
        f"{len(result.errors)} unparseable"
    )


@ingest_app.command("players")
def ingest_players(
    season: Annotated[int | None, typer.Option(help="Current season start year")] = None,
    dry_run: Annotated[bool, typer.Option(help="Parse only; don't write to Postgres")] = False,
) -> None:
    """Load every NBA Stats person into ref.players (the identity anchor)."""
    from swish.ingest.sources.nba_stats import players

    try:
        ctx, _ = _context("nba_stats", dry_run)
        with ctx.run("players", "all") as h:
            payload = h.fetch(players.request(season or default_current_season()))
            records = players.parse(payload.json())
            h.add_rows(len(records))
            if dry_run:
                typer.echo(f"Parsed {len(records)} players (dry run, nothing written)")
                return
            with session_factory().begin() as s:
                stats = players.load(s, records, _source_id("nba_stats"), h.run_id)
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(
        f"players: {stats.inserted} inserted, {stats.updated} updated, {stats.unchanged} unchanged"
    )


@ingest_app.command("seasons")
def ingest_seasons(
    first: Annotated[int, typer.Option(help="First season start year")] = 2010,
    last: Annotated[int | None, typer.Option(help="Last season start year")] = None,
    playoffs: Annotated[bool, typer.Option(help="Also load playoffs")] = True,
    playin: Annotated[bool, typer.Option(help="Also load play-in games (2020-21 on)")] = True,
    force: Annotated[bool, typer.Option(help="Reload finalised seasons from the network")] = False,
) -> None:
    """Games, game logs and season box/advanced stats -> stats.*, with reconciliation checks.

    Finalised seasons (before the current one, checks passed) are skipped unless --force;
    when they are reloaded without --force their cached responses are reused."""
    from swish.db.models.raw_meta import Watermark
    from swish.ingest.sources.nba_stats import season as season_mod
    from swish.quality.season_checks import run_season_checks

    current = default_current_season()
    seasons = season_range(first, last if last is not None else current)
    types = season_types(playoffs=playoffs, playin=playin)
    sessions = session_factory()
    source_id = _source_id("nba_stats")
    try:
        ctx, _ = _context("nba_stats", dry_run=False)
        with sessions.begin() as s:
            have_franchises = s.execute(text("SELECT count(*) FROM ref.franchises")).scalar_one()
        if not have_franchises:
            with ctx.run("franchises", "all") as h:
                payload = h.fetch(season_mod.franchise_request())
                with sessions.begin() as s:
                    res = season_mod.load_franchises(s, payload.json())
                h.add_rows(res.inserted)
            typer.echo(f"franchises: {res.inserted} loaded")

        for season_id in seasons:
            for stype in types:
                if stype == "playin" and season_id < PLAYIN_FIRST_SEASON:
                    continue
                part = f"{season_id}_{stype}"
                with sessions.begin() as s:
                    wm = s.get(Watermark, (source_id, "season", part))
                if wm is not None and wm.finalized and not force:
                    typer.echo(f"{part}: finalised, skipped")
                    continue
                finalisable = season_id < current
                reqs = season_mod.season_requests(
                    season_id, stype, finalized=finalisable and not force
                )
                with ctx.run("season", part) as h:
                    docs = [h.fetch(spec).json() for spec in reqs.all()]
                    parsed = season_mod.parse_season(season_id, stype, *docs)
                    if parsed.games.empty:
                        typer.echo(f"{part}: no games yet")
                        continue
                    with sessions.begin() as s:
                        rep = season_mod.load_season(s, parsed, source_id, h.run_id)
                        checks = run_season_checks(
                            s,
                            season_id,
                            stype,
                            current,
                            rep.unresolved_players,
                            rep.unknown_teams,
                            h.run_id,
                        )
                        blocking_ok = all(c.passed for c in checks if c.severity == "block")
                        s.merge(
                            Watermark(
                                source_id=source_id,
                                endpoint="season",
                                partition_key=part,
                                last_success_at=datetime.now(UTC),
                                last_event_date=max(parsed.games["game_date"]),
                                finalized=finalisable and blocking_ok,
                            )
                        )
                    h.add_rows(rep.player_logs.inserted + rep.player_logs.updated)
                failed = [c.name for c in checks if not c.passed]
                typer.echo(
                    f"{part}: {len(parsed.games)} games, "
                    f"{rep.player_logs.inserted} new player-games, "
                    f"{rep.revisions} revisions, {rep.team_splits} team splits"
                    + (f"  CHECKS FAILED: {', '.join(failed)}" if failed else "  checks ok")
                )
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(f"done ({ctx.fetcher.requests_sent} network requests, {ctx.cache_hits} from cache)")


@ingest_app.command("tracking")
def ingest_tracking(
    first: Annotated[int, typer.Option(help="First season start year")] = 2010,
    last: Annotated[int | None, typer.Option(help="Last season start year")] = None,
    family: Annotated[list[str] | None, typer.Option(help="Limit to these families")] = None,
    playoffs: Annotated[bool, typer.Option(help="Also load playoffs")] = True,
    force: Annotated[bool, typer.Option(help="Reload finalised seasons from the network")] = False,
) -> None:
    """Tracking, hustle and shot-zone families -> stats.player_tracking_* / hustle / shot_zones.

    Seasons before a family's probed first season are skipped; metrics before their own first
    season are stored as NULL. Run `swish ingest probe-coverage` first."""
    from swish.db.models.raw_meta import DataQualityResult, Watermark
    from swish.db.models.ref import PlayerIdMap
    from swish.ingest.sources.nba_stats import tracking as trk

    current = default_current_season()
    seasons = season_range(first, last if last is not None else current)
    types = ("regular", "playoffs") if playoffs else ("regular",)
    specs = [s for s in trk.BY_FAMILY.values() if not family or s.family in family]
    sessions = session_factory()
    source_id = _source_id("nba_stats")
    with sessions.begin() as s:
        firsts = trk.first_seasons(s)
        players = {
            k: v
            for k, v in s.execute(
                select(PlayerIdMap.provider_key, PlayerIdMap.player_id).where(
                    PlayerIdMap.provider == "nba_stats"
                )
            )
        }
    if not firsts:
        raise typer.BadParameter("no coverage data; run `swish ingest probe-coverage` first")
    try:
        ctx, _ = _context("nba_stats", dry_run=False)
        for spec in specs:
            fam_first = trk.family_first_season(spec, firsts)
            if fam_first is None:
                typer.echo(f"{spec.family}: no coverage observed, skipped")
                continue
            for season_id in seasons:
                if season_id < fam_first:
                    continue
                for stype in types:
                    part = f"{season_id}_{stype}"
                    endpoint = f"tracking:{spec.family}"
                    with sessions.begin() as s:
                        wm = s.get(Watermark, (source_id, endpoint, part))
                    if wm is not None and wm.finalized and not force:
                        continue
                    finalisable = season_id < current
                    req = trk.request(
                        spec.family, season_id, stype, finalized=finalisable and not force
                    )
                    with ctx.run(endpoint, part) as h:
                        df, extra = trk.parse(h.fetch(req).json(), spec)
                        if df.empty:
                            typer.echo(f"{spec.family} {part}: no rows yet")
                            continue
                        with sessions.begin() as s:
                            rep = trk.load_family(
                                s,
                                spec,
                                season_id,
                                stype,
                                df,
                                firsts,
                                players,
                                source_id,
                                h.run_id,
                            )
                            ok = not rep.unresolved_players
                            if rep.suspect:
                                s.add(
                                    DataQualityResult(
                                        run_id=h.run_id,
                                        check_name="tracking_completeness",
                                        table_name=f"stats.{spec.table}",
                                        severity="flag",
                                        passed=False,
                                        details={
                                            "season_id": season_id,
                                            "season_type": stype,
                                            "family": spec.family,
                                            "completeness": round(rep.completeness or 0, 3),
                                            "threshold": trk.COMPLETENESS_THRESHOLD,
                                        },
                                    )
                                )
                            s.add(
                                DataQualityResult(
                                    run_id=h.run_id,
                                    check_name="tracking_load",
                                    table_name=f"stats.{spec.table}",
                                    severity="block",
                                    passed=ok,
                                    details={
                                        "season_id": season_id,
                                        "season_type": stype,
                                        "family": spec.family,
                                        "rows": len(df),
                                        "masked_metrics": rep.masked_metrics,
                                        "unresolved_players": sorted(rep.unresolved_players),
                                        "unexpected_columns": extra,
                                        "completeness": rep.completeness,
                                    },
                                )
                            )
                            s.merge(
                                Watermark(
                                    source_id=source_id,
                                    endpoint=endpoint,
                                    partition_key=part,
                                    last_success_at=datetime.now(UTC),
                                    finalized=finalisable and ok,
                                )
                            )
                        h.add_rows(len(df))
                    note = (
                        f", {len(rep.masked_metrics)} metrics NULL (pre-coverage)"
                        if rep.masked_metrics
                        else ""
                    )
                    warn = f"  UNRESOLVED {sorted(rep.unresolved_players)}" if not ok else ""
                    if rep.suspect:
                        warn += f"  SUSPECT: only {rep.completeness:.0%} of games tracked"
                    extra_note = f"  new columns: {extra}" if extra else ""
                    typer.echo(f"{spec.family} {part}: {len(df)} rows{note}{warn}{extra_note}")
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(f"done ({ctx.fetcher.requests_sent} network requests, {ctx.cache_hits} from cache)")


def _id_maps() -> tuple[dict[str, int], dict[int, int]]:
    from swish.ingest.sources.nba_stats.season import _maps

    with session_factory().begin() as s:
        return _maps(s)


def _record_load(
    s: Any,
    run_id: int,
    check: str,
    table: str,
    season_id: int,
    stype: str,
    unresolved: set[str],
    unknown_teams: set[int],
    **details: Any,
) -> bool:
    from swish.db.models.raw_meta import DataQualityResult

    ok = not unresolved and not unknown_teams
    s.add(
        DataQualityResult(
            run_id=run_id,
            check_name=check,
            table_name=table,
            severity="block",
            passed=ok,
            details={
                "season_id": season_id,
                "season_type": stype,
                "unresolved_players": sorted(unresolved),
                "unknown_teams": sorted(unknown_teams),
                **details,
            },
        )
    )
    return ok


def _watermark(s: Any, source_id: int, endpoint: str, part: str, finalized: bool) -> None:
    from swish.db.models.raw_meta import Watermark

    s.merge(
        Watermark(
            source_id=source_id,
            endpoint=endpoint,
            partition_key=part,
            last_success_at=datetime.now(UTC),
            finalized=finalized,
        )
    )


def _finalised(source_id: int, endpoint: str, part: str) -> bool:
    from swish.db.models.raw_meta import Watermark

    with session_factory().begin() as s:
        wm = s.get(Watermark, (source_id, endpoint, part))
    return wm is not None and wm.finalized


@ingest_app.command("playtypes")
def ingest_playtypes(
    first: Annotated[int, typer.Option(help="First season start year")] = 2012,
    last: Annotated[int | None, typer.Option(help="Last season start year")] = None,
    playoffs: Annotated[bool, typer.Option(help="Also load playoffs")] = True,
    force: Annotated[bool, typer.Option(help="Reload finalised seasons from the network")] = False,
) -> None:
    """Synergy play types (offence and defence, per player-team) -> stats.player_play_types."""
    from swish.ingest.sources.nba_stats import playtypes as pt
    from swish.ingest.sources.nba_stats.season import _queue_unresolved

    current = default_current_season()
    seasons = season_range(first, last if last is not None else current)
    source_id = _source_id("nba_stats")
    players, franchises = _id_maps()
    try:
        ctx, _ = _context("nba_stats", dry_run=False)
        for season_id in seasons:
            for stype in season_types(playoffs=playoffs):
                part = f"{season_id}_{stype}"
                if _finalised(source_id, "playtypes", part) and not force:
                    continue
                finalisable = season_id < current
                total, unresolved, unknown, empty = 0, set[str](), set[int](), 0
                with ctx.run("playtypes", part) as h:
                    for play_type, grouping in pt.play_type_combos():
                        req = pt.play_type_request(
                            season_id, stype, play_type, grouping,
                            finalized=finalisable and not force,
                        )  # fmt: skip
                        df = pt.parse_play_types(h.fetch(req).json())
                        if df.empty:
                            empty += 1
                            continue
                        with session_factory().begin() as s:
                            rep = pt.load_play_types(
                                s, df, season_id, stype, play_type, grouping,
                                players, franchises, source_id, h.run_id,
                            )  # fmt: skip
                        total += rep.rows.inserted + rep.rows.updated
                        unresolved |= rep.unresolved_players
                        unknown |= rep.unknown_teams
                    combos = len(pt.play_type_combos())
                    if empty == combos:
                        typer.echo(f"playtypes {part}: no data (not covered)")
                        continue
                    with session_factory().begin() as s:
                        _queue_unresolved(s, unresolved, season_id, "synergyplaytypes")
                        ok = _record_load(
                            s, h.run_id, "playtypes_load", "stats.player_play_types",
                            season_id, stype, unresolved, unknown,
                            empty_combos=empty, rows_written=total,
                        )  # fmt: skip
                        _watermark(s, source_id, "playtypes", part, finalisable and ok)
                    h.add_rows(total)
                warn = f"  UNRESOLVED {sorted(unresolved)} {sorted(unknown)}" if not ok else ""
                typer.echo(f"playtypes {part}: {total} rows written, {empty}/{combos} empty{warn}")
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(f"done ({ctx.fetcher.requests_sent} network requests, {ctx.cache_hits} from cache)")


@ingest_app.command("matchups")
def ingest_matchups(
    first: Annotated[int, typer.Option(help="First season start year")] = 2016,
    last: Annotated[int | None, typer.Option(help="Last season start year")] = None,
    playoffs: Annotated[bool, typer.Option(help="Also load playoffs")] = True,
    force: Annotated[bool, typer.Option(help="Reload finalised seasons from the network")] = False,
) -> None:
    """Season defensive matchups (offensive player x defender) -> stats.defensive_matchups."""
    from swish.db.models.raw_meta import DataQualityResult
    from swish.ingest.sources.nba_stats import playtypes as pt
    from swish.ingest.sources.nba_stats.season import _queue_unresolved

    current = default_current_season()
    seasons = season_range(first, last if last is not None else current)
    source_id = _source_id("nba_stats")
    players, _ = _id_maps()
    try:
        ctx, _ = _context("nba_stats", dry_run=False)
        for season_id in seasons:
            for stype in season_types(playoffs=playoffs):
                part = f"{season_id}_{stype}"
                if _finalised(source_id, "matchups", part) and not force:
                    continue
                finalisable = season_id < current
                req = pt.matchup_request(season_id, stype, finalized=finalisable and not force)
                with ctx.run("matchups", part) as h:
                    df = pt.parse_matchups(h.fetch(req).json())
                    if df.empty:
                        typer.echo(f"matchups {part}: no data (not covered)")
                        continue
                    with session_factory().begin() as s:
                        partial = pt.matchups_partial(stype, finalisable, len(df))
                        rep = pt.load_matchups(
                            s, df, season_id, stype, players, source_id, h.run_id,
                            partial=partial,
                        )  # fmt: skip
                        _queue_unresolved(s, rep.unresolved_players, season_id, "matchups")
                        ok = _record_load(
                            s, h.run_id, "matchups_load", "stats.defensive_matchups",
                            season_id, stype, rep.unresolved_players, set(),
                            source_rows=rep.source_rows,
                        )  # fmt: skip
                        if partial:
                            s.add(
                                DataQualityResult(
                                    run_id=h.run_id, check_name="matchups_completeness",
                                    table_name="stats.defensive_matchups", severity="flag",
                                    passed=False,
                                    details={
                                        "season_id": season_id, "season_type": stype,
                                        "pairs": len(df),
                                        "threshold": (
                                            pt.MATCHUP_MIN_PAIRS_REGULAR
                                            if stype == "regular"
                                            else pt.MATCHUP_MIN_PAIRS_PLAYOFFS
                                        ),
                                    },
                                )
                            )  # fmt: skip
                        _watermark(s, source_id, "matchups", part, finalisable and ok)
                    h.add_rows(rep.rows.inserted + rep.rows.updated)
                warn = f"  UNRESOLVED {sorted(rep.unresolved_players)}" if not ok else ""
                typer.echo(
                    f"matchups {part}: {rep.source_rows} pairs, {rep.rows.inserted} new, "
                    f"{rep.rows.updated} revised{warn}"
                )
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(f"done ({ctx.fetcher.requests_sent} network requests, {ctx.cache_hits} from cache)")


@ingest_app.command("pbp")
def ingest_pbp(
    first: Annotated[int, typer.Option(help="First season start year")] = 2010,
    last: Annotated[int | None, typer.Option(help="Last season start year")] = None,
    playoffs: Annotated[bool, typer.Option(help="Also load playoffs")] = True,
    playin: Annotated[bool, typer.Option(help="Also load play-in games")] = True,
    limit: Annotated[int | None, typer.Option(help="Stop after this many games")] = None,
    oldest_first: Annotated[bool, typer.Option(help="Oldest games first")] = False,
    game: Annotated[list[str] | None, typer.Option(help="Only these game ids")] = None,
    rebuild: Annotated[
        bool,
        typer.Option(help="Re-run games already loaded (finished ones too), from cached responses"),
    ] = False,
) -> None:
    """Play-by-play -> stats.pbp_events, and lineup stints -> stats.lineup_stints.

    One request per game (plus ``gamerotation`` when starters can't be inferred). Resumable:
    games already loaded and checked are skipped. Newest games first by default."""
    from datetime import timedelta

    from swish.db.models.raw_meta import DataQualityResult
    from swish.ingest.sources.nba_stats import pbp
    from swish.ingest.sources.nba_stats.pbp_load import load_and_record

    current = default_current_season()
    seasons = season_range(first, last if last is not None else current)
    types = list(season_types(playoffs=playoffs, playin=playin))
    source_id = _source_id("nba_stats")
    players, franchises = _id_maps()
    sessions = session_factory()
    with sessions.begin() as s:
        rows = s.execute(
            text(
                f"""
                SELECT g.game_id, g.game_date, g.season_id, g.season_type
                FROM stats.games g
                WHERE g.was_played AND g.season_id = ANY(:seasons)
                  AND g.season_type = ANY(:types)
                  AND (CAST(:games AS text[]) IS NULL OR g.game_id = ANY(:games))
                  AND (NOT :rebuild OR EXISTS (
                      SELECT 1 FROM stats.pbp_events e
                      WHERE e.game_id = g.game_id AND e.source_id = :src))
                  AND (:rebuild OR NOT EXISTS (
                      SELECT 1 FROM raw_meta.watermarks w
                      WHERE w.endpoint = 'pbp' AND w.partition_key = g.game_id
                        AND w.finalized))
                ORDER BY g.game_date {"ASC" if oldest_first else "DESC"}, g.game_id
                """
            ),
            {
                "seasons": seasons,
                "types": types,
                "games": game,
                "rebuild": rebuild,
                "src": source_id,
            },
        ).all()
    if limit is not None:
        rows = rows[:limit]
    typer.echo(f"{len(rows)} games to load")
    stale_before = date.today() - timedelta(days=2)
    done = failed = fallback = skipped = 0
    try:
        ctx, _ = _context("nba_stats", dry_run=False)
        with ctx.run("pbp", f"{seasons[0]}-{seasons[-1]}", {"games": len(rows)}) as h:
            for game_id, game_date, season_id, stype in rows:
                final = game_date < stale_before
                # One game's server errors (e.g. repeated HTTP 504) skip that game, which stays
                # unfinished and is retried next run. Blocks still stop the run, and so does an
                # outage: the circuit breaker opens after 10 consecutive failed requests.
                try:
                    actions = pbp.parse_actions(
                        h.fetch(pbp.pbp_request(game_id, finalized=final)).json()
                    )

                    def rotation(gid: str = game_id, fin: bool = final) -> list[pbp.RotationShift]:
                        return pbp.parse_rotation(
                            h.fetch(pbp.rotation_request(gid, finalized=fin)).json()
                        )

                    with sessions.begin() as s:
                        rep = load_and_record(
                            s, game_id=game_id, season_id=season_id, season_type=stype,
                            actions=actions, rotation=rotation, players=players,
                            franchises=franchises, source_id=source_id, run_id=h.run_id,
                            finalize=final,
                        )  # fmt: skip
                    ok = rep is not None and rep.ok
                except (RetryableError, FetchError, SchemaDriftError) as exc:
                    skipped += 1
                    why = f"{type(exc).__name__}: {exc}"
                    typer.echo(f"skipped {game_id}: {why}", err=True)
                    with sessions.begin() as s:
                        s.add(
                            DataQualityResult(
                                run_id=h.run_id, check_name="pbp_fetch",
                                table_name="stats.pbp_events", severity="flag", passed=False,
                                details={"season_id": season_id, "season_type": stype,
                                         "game_id": game_id, "error": why},
                            )
                        )  # fmt: skip
                    continue
                done += 1
                failed += not ok
                fallback += bool(rep and rep.lineup_source == "rotation")
                h.add_rows(rep.events if rep else 0)
                if done % 50 == 0 or done == len(rows):
                    typer.echo(
                        f"{done}/{len(rows)} games (latest {game_id} {game_date}); "
                        f"{fallback} via gamerotation, {failed} with stint problems; "
                        f"{ctx.fetcher.requests_sent} requests",
                    )
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(
        f"done: {done} games, {failed} with stint problems, {fallback} via gamerotation, "
        f"{skipped} skipped after server errors (retried next run)"
    )


@ingest_app.command("pbp-bulk")
def ingest_pbp_bulk(
    first: Annotated[int, typer.Option(help="First season start year")] = 2010,
    last: Annotated[int, typer.Option(help="Last season start year")] = 2022,
    playoffs: Annotated[bool, typer.Option(help="Also load playoffs")] = True,
    playin: Annotated[bool, typer.Option(help="Also load play-in games")] = True,
    rebuild: Annotated[
        bool, typer.Option(help="Re-run every game in the files, finished ones too")
    ] = False,
) -> None:
    """Play-by-play from downloaded SportsDataverse ``nba_stats_pbp`` files (one per season,
    in data/raw/sportsdataverse/nba_stats_pbp/), through the same stint builder and checks as
    ``ingest pbp``. Games already finished are skipped; gamerotation fallbacks still come from
    NBA Stats (rate-limited)."""
    import pandas as pd

    from swish.ingest.sources.nba_stats import pbp
    from swish.ingest.sources.nba_stats.pbp_load import load_and_record
    from swish.ingest.sources.sportsdataverse import pbp as sdv

    settings = get_settings()
    load_policy(sdv.SOURCE, settings.sources_dir).require_approved()
    sdv_source = _source_id(sdv.SOURCE)
    players, franchises = _id_maps()
    types = list(season_types(playoffs=playoffs, playin=playin))
    sessions = session_factory()
    recorder = SqlRunRecorder(sessions)
    totals = {"games": 0, "problems": 0, "rotation": 0, "skipped": 0, "not_in_file": 0}
    try:
        nba, _ = _context("nba_stats", dry_run=False)
        with nba.run("pbp_rotation", f"bulk {first}-{last}") as hr:
            for season_id in season_range(first, last):
                path = sdv.LOCAL_DIR / sdv.file_name(season_id)
                if not path.exists():
                    typer.echo(f"{season_id}: {path} not downloaded, skipped")
                    continue
                with sessions.begin() as s:
                    wanted = {
                        g
                        for (g,) in s.execute(
                            text(
                                """
                                SELECT g.game_id FROM stats.games g
                                WHERE g.was_played AND g.season_id = :s
                                  AND g.season_type = ANY(:t)
                                  AND (:rebuild OR NOT EXISTS (
                                      SELECT 1 FROM raw_meta.watermarks w
                                      WHERE w.endpoint = 'pbp'
                                        AND w.partition_key = g.game_id AND w.finalized))
                                  -- a rebuild leaves games fetched from NBA Stats to `ingest pbp`
                                  AND NOT (:rebuild AND EXISTS (
                                      SELECT 1 FROM stats.pbp_events e
                                      WHERE e.game_id = g.game_id AND e.source_id <> :sdv))
                                """
                            ),
                            {"s": season_id, "t": types, "rebuild": rebuild, "sdv": sdv_source},
                        )
                    }
                run_id = recorder.start_run(
                    sdv.SOURCE, "pbp_bulk", str(season_id), {"file": path.name}
                )
                recorder.record_payload(run_id, sdv.SOURCE, sdv.payload(path, season_id))
                cols = [*sdv.COLUMNS, "game_id", "order_index"]
                df = pd.read_parquet(path, columns=cols)
                seen = set()
                done = problems = rotation_used = skipped = 0
                status, error = "success", None
                try:
                    for game_id, actions in sdv.games(df, wanted):
                        seen.add(game_id)
                        stype = sdv.SEASON_TYPE_PREFIX.get(game_id[:3], "regular")

                        def rotation(gid: str = game_id) -> list[pbp.RotationShift]:
                            req = pbp.rotation_request(gid, finalized=True)
                            return pbp.parse_rotation(hr.fetch(req).json())

                        try:
                            with sessions.begin() as s:
                                rep = load_and_record(
                                    s, game_id=game_id, season_id=season_id, season_type=stype,
                                    actions=actions, rotation=rotation, players=players,
                                    franchises=franchises, source_id=sdv_source, run_id=run_id,
                                    finalize=True,
                                )  # fmt: skip
                        except (RetryableError, FetchError, SchemaDriftError) as exc:
                            skipped += 1
                            typer.echo(f"skipped {game_id}: {type(exc).__name__}: {exc}", err=True)
                            continue
                        done += 1
                        problems += not (rep is not None and rep.ok)
                        rotation_used += bool(rep and rep.lineup_source == "rotation")
                except BaseException as exc:
                    status, error = "failed", f"{type(exc).__name__}: {exc}"
                    raise
                finally:
                    recorder.finish_run(run_id, status, 0, done, error)
                missing = len(wanted - seen)
                for k, v in (("games", done), ("problems", problems), ("rotation", rotation_used),
                             ("skipped", skipped), ("not_in_file", missing)):  # fmt: skip
                    totals[k] += v
                typer.echo(
                    f"{season_id}: {done} games loaded, {problems} with stint problems, "
                    f"{rotation_used} via gamerotation, {skipped} skipped, "
                    f"{missing} not in the file (left for `ingest pbp`)"
                )
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(f"done: {totals}")


@ingest_app.command("transactions")
def ingest_transactions() -> None:
    """NBA.com player-movement feed (July 2015 on) -> assets.transactions / transaction_assets."""
    from swish.ingest.sources.nba_stats import transactions as tx
    from swish.ingest.sources.nba_stats.transport import NbaStaticTransport

    settings = get_settings()
    policy = load_policy("nba_stats", settings.sources_dir)
    sessions = session_factory()
    ctx = IngestionContext.build(
        policy, NbaStaticTransport(), RawStore(settings.raw_store), SqlRunRecorder(sessions),
        cache=SqlPayloadCache(sessions),
    )  # fmt: skip
    players, franchises = _id_maps()
    source_id = _source_id("nba_stats")
    try:
        with ctx.run("transactions", "all") as h:
            movements = tx.parse(h.fetch(tx.request()).json())
            with sessions.begin() as s:
                # People missing from ref.players here never played an NBA game (camp and
                # Exhibit 10 signings): kept by NBA person id, not queued for identity review.
                rep = tx.load(s, movements, players, franchises, source_id, h.run_id)
            h.add_rows(rep.assets)
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(
        f"{rep.transactions} transactions, {rep.assets} movements; "
        f"{len(rep.unresolved_players)} people not in ref.players (never played; kept by NBA id), "
        f"{rep.unparsed_from} trade rows without a recognised sending team"
    )


@ingest_app.command("standings")
def ingest_standings(
    first: Annotated[int, typer.Option(help="first season_id")] = 2012,
    last: Annotated[int, typer.Option(help="last season_id")] = 2026,
) -> None:
    """NBA standings -> ref.team_seasons (conference and division per season)."""
    from swish.ingest.sources.nba_stats import standings as st
    from swish.ingest.sources.nba_stats.transport import NbaApiTransport

    settings = get_settings()
    policy = load_policy("nba_stats", settings.sources_dir)
    sessions = session_factory()
    ctx = IngestionContext.build(
        policy, NbaApiTransport(), RawStore(settings.raw_store), SqlRunRecorder(sessions),
        cache=SqlPayloadCache(sessions),
    )  # fmt: skip
    _, franchises = _id_maps()
    source_id = _source_id("nba_stats")
    total = 0
    for season in range(first, last + 1):
        try:
            with ctx.run("standings", str(season)) as h:
                rows = st.parse(h.fetch(st.request(season)).json())
                with sessions.begin() as s:
                    n = st.load(s, rows, season, franchises, source_id, h.run_id)
                h.add_rows(n)
                total += n
        except Exception as exc:
            _guard(exc)
            return
    typer.echo(f"{total} team-seasons written ({first}-{last})")


@ingest_app.command("schedule")
def ingest_schedule(
    season: Annotated[int, typer.Option(help="season_id (start year)")] = 2026,
) -> None:
    """NBA league schedule -> unplayed regular-season games in stats.games (for simulation)."""
    from swish.ingest.sources.nba_stats import schedule as sc
    from swish.ingest.sources.nba_stats.transport import NbaApiTransport

    settings = get_settings()
    policy = load_policy("nba_stats", settings.sources_dir)
    sessions = session_factory()
    ctx = IngestionContext.build(
        policy, NbaApiTransport(), RawStore(settings.raw_store), SqlRunRecorder(sessions),
        cache=SqlPayloadCache(sessions),
    )  # fmt: skip
    _, franchises = _id_maps()
    source_id = _source_id("nba_stats")
    try:
        with ctx.run("schedule", str(season)) as h:
            games = sc.parse(h.fetch(sc.request(season)).json())
            with sessions.begin() as s:
                n = sc.load(s, games, season, franchises, source_id, h.run_id)
            h.add_rows(n)
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(f"{len(games)} regular-season games in the schedule; {n} unplayed games added")


def _curated_check(load: bool) -> None:
    from swish.ingest.sources.curated import (
        cba,
        contracts,
        dead_money,
        identity,
        minimum_scale,
        picks,
        rookie_scale,
    )
    from swish.ingest.sources.curated.common import blocking

    sessions = session_factory()
    params, issues = cba.parse(CURATED / "cba" / "parameters.yaml")
    scale_rows, scale_issues = rookie_scale.parse(CURATED / "cba" / "rookie_scale.yaml")
    min_scale_rows, min_scale_issues = minimum_scale.parse(CURATED / "cba" / "minimum_scale.yaml")
    dead_money_rows: list[dead_money.DeadMoneyRecord] = []
    if (CURATED / "cba" / "dead_money.yaml").exists():
        dead_money_rows, dm_issues = dead_money.parse(CURATED / "cba" / "dead_money.yaml")
        issues += dm_issues
    issues += scale_issues + min_scale_issues
    pick_rows: list[picks.Movement] = []
    if (CURATED / "picks" / "pick_movements.yaml").exists():
        pick_rows, pick_issues = picks.parse(CURATED / "picks" / "pick_movements.yaml")
        issues += pick_issues
    aliases: list[identity.Alias] = []
    if (CURATED / "identity" / "player_aliases.yaml").exists():
        aliases, alias_issues = identity.parse(CURATED / "identity" / "player_aliases.yaml")
        issues += alias_issues
    ledgers = sorted(p for p in (CURATED / "contracts").glob("*.csv") if not p.name.startswith("_"))
    records, c_issues = contracts.read(ledgers)
    issues += c_issues
    with sessions.begin() as s:
        if load and not blocking(issues):
            # Cap parameters first: contract checks compare cap hits against them.
            cba.load(s, params)
            rookie_scale.load(s, scale_rows)
            minimum_scale.load(s, min_scale_rows)
            if dead_money_rows:
                dead_money.load(s, dead_money_rows)
            picks.load(s, pick_rows)
            n_aliases, alias_load_issues = identity.load(s, aliases)
            typer.echo(f"{n_aliases} player-id alias(es) written")
            issues += alias_load_issues
            s.flush()
        issues += contracts.validate_against_db(s, records)
        for issue in issues:
            typer.secho(str(issue), fg="red" if issue.severity == "block" else "yellow")
        typer.echo(
            f"{len(params)} cap parameters, {len(scale_rows)} rookie-scale rows, "
            f"{len(min_scale_rows)} minimum-scale rows, "
            f"{len(dead_money_rows)} dead money records, {len(pick_rows)} pick movements, "
            f"{len(aliases)} player-id aliases, "
            f"{len(records)} contracts in {len(ledgers)} ledger "
            f"file(s): {len(blocking(issues))} blocking, "
            f"{len(issues) - len(blocking(issues))} warnings"
        )
        if blocking(issues):
            s.rollback()
            raise typer.Exit(1)
        if not load:
            return
        recorder = SqlRunRecorder(sessions)
        run_id = recorder.start_run(
            "curated", "curated_load", None, {"ledgers": [p.name for p in ledgers]}
        )
        n_contracts, n_years = contracts.load(s, records, _source_id("curated"), run_id)
    recorder.finish_run(run_id, "success", 0, n_years, None)
    typer.echo(f"loaded {len(params)} cap parameters, {n_contracts} contracts ({n_years} seasons)")
    _build_estimates()


def _build_estimates() -> None:
    from swish.finance.build import build

    with session_factory().begin() as s:
        rep = build(s)
    methods = ", ".join(f"{m} {n}" for m, n in sorted(rep.by_method.items()))
    typer.echo(
        f"salary estimates: {rep.contract_years - rep.without_estimate}/{rep.contract_years} "
        f"contract-seasons ({methods}); {rep.without_estimate} with no defensible estimate; "
        f"{rep.declined} declined option season(s) skipped"
    )


@curated_app.command("validate")
def curated_validate() -> None:
    """Check the CBA parameters and contract ledger without writing anything."""
    _curated_check(load=False)


@curated_app.command("load")
def curated_load() -> None:
    """Validate, then load cap parameters and replace all curated contracts (one transaction)."""
    _curated_check(load=True)


@ingest_app.command("draft")
def ingest_draft() -> None:
    """Draft year, round and pick for every player (one request covers all drafts)."""
    from swish.ingest.sources.nba_stats import draft

    sessions = session_factory()
    try:
        ctx, _ = _context("nba_stats", dry_run=False)
        with ctx.run("draft_history", "all") as h:
            doc = h.fetch(draft.request()).json()
            with sessions.begin() as s:
                updated, unchanged, missing = draft.load(s, doc, h.run_id)
            h.add_rows(updated)
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(
        f"draft history: {updated} players updated, {unchanged} unchanged, "
        f"{missing} drafted players never reached ref.players (no NBA appearance)"
    )


@ingest_app.command("rosters")
def ingest_rosters(
    season: Annotated[int | None, typer.Option(help="Season start year")] = None,
) -> None:
    """Snapshot every team's current roster -> assets.roster_snapshots (dated today)."""
    from swish.db.models.ref import Franchise
    from swish.ingest.sources.nba_stats import rosters

    season_id = season or default_current_season()
    sessions = session_factory()
    source_id = _source_id("nba_stats")
    with sessions.begin() as s:
        teams = s.execute(
            select(Franchise.nba_team_id, Franchise.franchise_id, Franchise.canonical_name)
        ).all()
    if not teams:
        raise typer.BadParameter("no franchises loaded; run `swish ingest seasons` first")
    today = date.today()
    total = unresolved = 0
    try:
        ctx, _ = _context("nba_stats", dry_run=False)
        for nba_team_id, franchise_id, name in sorted(teams, key=lambda t: t[2]):
            if nba_team_id is None:
                continue
            with ctx.run("roster", f"{season_id}_{nba_team_id}") as h:
                doc = h.fetch(rosters.request(int(nba_team_id), season_id)).json()
                with sessions.begin() as s:
                    rep = rosters.load(s, doc, franchise_id, season_id, today, source_id, h.run_id)
                h.add_rows(rep.players)
            total += rep.players
            unresolved += len(rep.unresolved)
            warn = f"  UNRESOLVED {sorted(rep.unresolved)}" if rep.unresolved else ""
            typer.echo(f"{name:<26} {rep.players:>2} players ({rep.two_way} two-way){warn}")
    except Exception as exc:
        _guard(exc)
        return
    typer.echo(f"{total} roster rows as of {today}, {unresolved} unresolved")


estimates_app = typer.Typer(help="The salary assumption layer", no_args_is_help=True)
app.add_typer(estimates_app, name="estimates")


@estimates_app.command("build")
def estimates_build() -> None:
    """Rebuild finance.salary_estimates from the ledger (also runs after `curated load`)."""
    _build_estimates()


def _usd(v: int | None) -> str:
    return "—" if v is None else f"${v / 1e6:,.2f}M"


@app.command()
def payroll(
    team: Annotated[str, typer.Option(help="Abbreviation (BKN) or part of the name")],
    season: Annotated[int | None, typer.Option(help="Season start year")] = None,
) -> None:
    """Team payroll from the latest roster: observed vs assumed vs missing, with ranges."""
    from swish.finance.payroll import OBSERVED, team_payroll

    with session_factory().begin() as s:
        p = team_payroll(s, team, season or default_current_season())
    typer.echo(f"{p.team} {p.season_id}-{(p.season_id + 1) % 100:02d}, roster as of {p.as_of}\n")
    for line in p.lines:
        kind = (
            "MISSING"
            if line.estimate is None
            else "observed"
            if line.method in OBSERVED
            else "ASSUMED"
        )
        rng = "" if line.low == line.high else f"  ({_usd(line.low)}-{_usd(line.high)})"
        why = line.basis or (
            "no ledger entry" if line.contract_key is None else "no defensible estimate"
        )
        typer.echo(f"  {line.player:<22} {kind:<8} {_usd(line.estimate):>9}{rng:<24} {why}")
    if p.dead_money_lines:
        typer.echo("\n  Dead money:")
        for dm in p.dead_money_lines:
            notes = f" ({dm.notes})" if dm.notes else ""
            typer.echo(f"    {dm.player:<20} {dm.kind:<18} {_usd(dm.amount):>9}{notes}")
    if p.cap_hold_lines:
        typer.echo("\n  Cap holds:")
        for ch in p.cap_hold_lines:
            target = ch.player or "Team exception / roster hold"
            notes = f" ({ch.notes})" if ch.notes else ""
            typer.echo(f"    {target:<20} {ch.kind:<18} {_usd(ch.amount):>9}{notes}")
    est, low, high = p.total(), p.total("low"), p.total("high")
    dm_note = f", dead money {_usd(p.dead_money_total)}" if p.dead_money_total else ""
    assumed_val = est - p.observed_total - p.dead_money_total
    typer.echo(
        f"\n  payroll estimate {_usd(est)}  (range {_usd(low)}-{_usd(high)}); "
        f"observed {_usd(p.observed_total)}, assumed {_usd(assumed_val)}{dm_note}; "
        f"{len(p.missing)} player(s) missing"
    )
    for name, value in sorted(p.thresholds.items(), key=lambda kv: kv[1]):
        if p.missing:
            status = "unknown (missing salaries)"
        elif high < value:
            status = "below"
        elif low > value:
            status = "ABOVE"
        else:
            status = "uncertain (range crosses it)"
        typer.echo(f"  {name:<13} {_usd(value):>9}  {status}")
    if not p.dead_money_lines and not p.cap_hold_lines:
        typer.echo("  Excludes dead money and cap holds (none recorded), and incentive bonuses.")


@app.command()
def quality(
    season: Annotated[int | None, typer.Option(help="Only this season")] = None,
) -> None:
    """Latest data-quality result per check and season partition."""
    with session_factory().begin() as s:
        rows = s.execute(
            text(
                """
                SELECT DISTINCT ON (details->>'season_id', details->>'season_type', check_name)
                       details->>'season_id', details->>'season_type', check_name, severity,
                       passed, details
                FROM raw_meta.data_quality_results
                WHERE details ? 'season_id'
                  AND (CAST(:season AS int) IS NULL OR (details->>'season_id')::int = :season)
                ORDER BY details->>'season_id', details->>'season_type', check_name,
                         created_at DESC
                """
            ),
            {"season": season},
        ).all()
    for sid, stype, name, sev, ok, details in rows:
        mark = "ok  " if ok else ("FAIL" if sev == "block" else "warn")
        extra = {k: v for k, v in details.items() if k not in ("season_id", "season_type")}
        typer.echo(f"{mark} {sid} {stype:<8} {name:<36} {extra}")


features_app = typer.Typer(help="Versioned feature sets (docs/05 §5.1)", no_args_is_help=True)
app.add_typer(features_app, name="features")
ml_app = typer.Typer(help="Model fitting (Player DNA)", no_args_is_help=True)
app.add_typer(ml_app, name="ml")
sim_app = typer.Typer(help="Simulation (Front Office)", no_args_is_help=True)
app.add_typer(sim_app, name="sim")
gm_app = typer.Typer(help="AI General Manager", no_args_is_help=True)
app.add_typer(gm_app, name="gm")
picks_app = typer.Typer(help="Draft-pick ledger", no_args_is_help=True)
app.add_typer(picks_app, name="picks")


@features_app.command("build")
def features_build(
    first: Annotated[int, typer.Option(help="First season start year")] = 2010,
    last: Annotated[int | None, typer.Option(help="Last season start year")] = None,
    train_through: Annotated[
        int, typer.Option(help="Last season used to fit shrinkage priors")
    ] = 2023,
) -> None:
    """Player-season feature set v1 -> features.player_season_features (replaces the version)."""
    from sqlalchemy import delete

    from swish.db.models.ml import FeatureSet, PlayerSeasonFeatures
    from swish.db.upsert import upsert
    from swish.features import player_season as ps
    from swish.ingest.framework import code_version

    last = last if last is not None else default_current_season()
    with session_factory().begin() as s:
        built = ps.compute(ps.load_inputs(s, first, last), train_through)
        s.execute(
            delete(PlayerSeasonFeatures).where(
                PlayerSeasonFeatures.feature_set_version == ps.VERSION
            )
        )
        s.merge(
            FeatureSet(
                version=ps.VERSION,
                description="Player-season rates, shares and EB-shrunk percentages; "
                "within-season z-scores vs qualified players (docs/05 §5.1).",
                spec=ps.spec(),
                params={**built.params, "seasons": [first, last]},
                code_version=code_version(),
            )
        )
        s.flush()
        rows = ps.to_rows(built)
        upsert(
            s, PlayerSeasonFeatures.__table__, rows,
            ["feature_set_version", "player_id", "season_id"], ["raw", "z"],
        )  # fmt: skip
    f = built.frame
    typer.echo(
        f"{ps.VERSION}: {len(rows)} player-seasons ({int(f.qualified.sum())} qualified), "
        f"tiers {f.tier.value_counts().to_dict()}; TS% prior k={built.params['ts_prior_k']:.1f}, "
        f"rim FG% prior k={built.params['rim_dfg_prior_k']:.1f}"
    )


@ml_app.command("archetypes")
def ml_archetypes(
    k: Annotated[int, typer.Option(help="Number of archetypes (from the K-selection report)")] = 7,
    train_through: Annotated[int, typer.Option(help="Last training season")] = 2023,
    seed: Annotated[int, typer.Option(help="Random seed")] = 20261126,
) -> None:
    """Fit the GMM archetype model, store memberships and centroid profiles (labels: proposed)."""
    import json

    from swish.ingest.framework import code_version
    from swish.models.archetypes import labels
    from swish.models.archetypes.run import run

    with session_factory().begin() as s:
        fitted = run(s, k, train_through, seed, code_version())
        s.flush()
        label_file = labels.HERE / f"labels_gmm_full_k{k}_v1.yaml"
        problems = labels.apply(s, fitted.model_id) if label_file.exists() else ["no label file"]
    m = fitted.metrics
    typer.echo(
        f"model_id {fitted.model_id}: K={fitted.k}, trained on {m['n_train']} player-seasons"
    )
    typer.echo(json.dumps({key: v for key, v in m.items() if "shares" not in key}, indent=2))
    for a in range(fitted.k):
        top = sorted(fitted.centroids[a].items(), key=lambda kv: -abs(kv[1]))[:6]
        ex = ", ".join(f"{e['name']} {e['season_id']}" for e in fitted.exemplars[a][:4])
        typer.echo(f"\n[{a}] n={fitted.sizes[a]}  " + "  ".join(f"{f} {v:+.2f}" for f, v in top))
        typer.echo(f"    {ex}")
    typer.echo("labels: " + ("applied (proposed)" if not problems else "; ".join(problems)))


@ml_app.command("rapm")
def ml_rapm(
    report: Annotated[Path, typer.Option(help="Evaluation report with chosen settings")] = Path(
        "research/reports/rapm_eval.json"
    ),
    last: Annotated[int | None, typer.Option(help="Last season to rate")] = None,
) -> None:
    """Fit SWISH-RAPM windows for every season and store ratings in ml.player_ratings."""
    from swish.ingest.framework import code_version
    from swish.models.rapm.run import run

    with session_factory().begin() as s:
        model_id, n = run(s, report, last or default_current_season(), code_version())
    typer.echo(f"model_id {model_id}: {n} player-season ratings stored")


@ml_app.command("similarity")
def ml_similarity(
    report: Annotated[Path, typer.Option(help="Evaluation report (chosen metric)")] = Path(
        "research/reports/similarity_eval.json"
    ),
) -> None:
    """Store the 10 nearest player-seasons (with explanations) for every qualified one."""
    from swish.ingest.framework import code_version
    from swish.models.similarity.run import run

    with session_factory().begin() as s:
        model_id, n = run(s, report, code_version())
    typer.echo(f"model_id {model_id}: {n} neighbour rows stored")


@ml_app.command("undervaluation")
def ml_undervaluation() -> None:
    """Store basketball-undervaluation scores (impact vs conventional stats) for rated seasons."""
    from swish.ingest.framework import code_version
    from swish.models.undervaluation.run import run

    with session_factory().begin() as s:
        model_id, n = run(s, code_version())
    typer.echo(f"model_id {model_id}: {n} player-season scores stored")


@ml_app.command("surplus")
def ml_surplus(
    contract_season: Annotated[
        int, typer.Option(help="season whose minimum deals set replacement")
    ] = 2026,
    from_season: Annotated[int, typer.Option(help="first contract season to value")] = 2026,
) -> None:
    """Fit the open-market value curve and store contract surplus per contract season."""
    from swish.ingest.framework import code_version
    from swish.models.valuation.run import run

    with session_factory().begin() as s:
        model_id, n = run(s, code_version(), contract_season, from_season)
    typer.echo(f"model_id {model_id}: {n} contract-season surplus rows stored")


@sim_app.command("season")
def sim_season(
    season: Annotated[int, typer.Option(help="season_id")] = 2026,
    iters: Annotated[int, typer.Option(help="Monte Carlo iterations")] = 10000,
    seed: Annotated[int, typer.Option()] = 0,
) -> None:
    """Simulate the rest of the season (playoffs, title, 2027 lottery) and store the run."""
    from swish.ingest.framework import code_version
    from swish.models.team_strength.run import run

    with session_factory().begin() as s:
        run_id, lg = run(s, season, iters, seed, code_version())
    typer.echo(f"sim run {run_id}: {iters} iterations; " + "; ".join(lg.notes))


@gm_app.command("ask")
def gm_ask(question: Annotated[str, typer.Argument(help="question for the AI GM")]) -> None:
    """Ask the AI GM (needs SWISH_GEMINI_API_KEY or GEMINI_API_KEY)."""
    from swish.gm import agent

    client, model = agent.gemini_from_settings()
    with session_factory()() as s:
        a = agent.ask(s, question, client, model_name=model)
    typer.echo(a.answer)
    bad = a.report.ungrounded_numbers + a.report.ungrounded_names
    status = "grounded" if a.grounded else f"NOT grounded: {bad}"
    typer.echo(f"\n[{model} · {a.seconds}s · {len(a.trace)} tool calls · {status}]")


@picks_app.command("report")
def picks_report(
    team: Annotated[str | None, typer.Option(help="show one team's picks")] = None,
) -> None:
    """Derive current pick ownership from the cited movements; list gaps for curation."""
    from collections import Counter

    from swish.trade import picks as pk

    with session_factory()() as s:
        r = pk.derive(pk.load_moves(s), pk.current_teams(s))
    own = r["ownership"]
    typer.echo(f"{len(own)} picks (2027-2033): " + ", ".join(
        f"{k} {v}" for k, v in Counter(o.status for o in own).items()))  # fmt: skip
    sw, co, un = len(r["swaps"]), len(r["composite"]), len(r["unresolved"])
    typer.echo(f"swap rights {sw}, composite {co}, unresolved {un} (listed separately)")
    for o in own:
        if o.status == "inconsistent":
            typer.secho(f"  INCONSISTENT {o.year} R{o.round} {o.original}: {o.note}", fg="yellow")
    if team:
        t = team.upper()
        for o in own:
            if o.holder == t or o.original == t:
                tag = (
                    "own"
                    if o.holder == o.original
                    else (f"holds {o.original}'s" if o.holder == t else f"traded to {o.holder}")
                )
                extra = " (assumed own)" if o.assumed_own else ""
                prot = f" [{o.protection}]" if o.protection else ""
                typer.echo(f"  {o.year} R{o.round} {tag}{prot}{extra}")


@ml_app.command("label-archetypes")
def ml_label_archetypes(
    model_id: Annotated[int, typer.Option(help="ml.models.model_id")],
) -> None:
    """Re-apply the label file for an archetype model (after editing or approving labels)."""
    from swish.models.archetypes import labels

    with session_factory().begin() as s:
        problems = labels.apply(s, model_id)
    typer.echo("labels applied" if not problems else "\n".join(problems))


@app.command()
def health(
    out: Annotated[Path, typer.Option(help="Where to write the HTML page")] = Path(
        "reports/data-health.html"
    ),
) -> None:
    """Data-health page: coverage, reconciliation, failed checks, runs, Phase 2 criteria."""
    from swish.quality.health import collect, render_html

    with session_factory().begin() as s:
        rep = collect(s)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_html(rep), encoding="utf-8")
    for c in rep.criteria:
        typer.echo(f"{'met    ' if c.passed else 'NOT MET'}  {c.name}: {c.detail}")
    unexplained = [f for f in rep.failures if not f["explained"]]
    typer.echo(f"{len(rep.failures)} failed checks ({len(unexplained)} unexplained); wrote {out}")


@app.command()
def coverage() -> None:
    """Print the first and last season with data for each probed metric family."""
    with session_factory().begin() as s:
        rows = s.execute(
            text(
                """
                SELECT split_part(metric_key, '.', 2) AS family, season_type,
                       MIN(first_season_id) AS first_season, MAX(last_season_id) AS last_season,
                       COUNT(*) AS metrics
                FROM ref.metric_coverage_summary GROUP BY 1, 2 ORDER BY 1, 2
                """
            )
        ).all()
    for fam, stype, first, last, n in rows:
        typer.echo(f"{fam:<24} {stype:<9} {first}-{last}  ({n} metrics)")


if __name__ == "__main__":
    app()
