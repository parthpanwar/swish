"""``swish`` command line. Run ``swish --help``."""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Annotated

import typer
from sqlalchemy import select, text

from swish.config import get_settings
from swish.db.engine import session_factory
from swish.db.models.ref import Source
from swish.ingest.errors import BlockedError, CircuitOpenError, SourceNotApprovedError
from swish.ingest.framework import (
    IngestionContext,
    InMemoryRunRecorder,
    RunRecorder,
    SqlPayloadCache,
    SqlRunRecorder,
)
from swish.ingest.policy import load_policy
from swish.ingest.rawstore import RawStore
from swish.seasons import season_range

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
    types = ("regular", "playoffs") if playoffs else ("regular",)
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


def _curated_check(load: bool) -> None:
    from swish.ingest.sources.curated import cba, contracts, dead_money, minimum_scale, rookie_scale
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
            s.flush()
        issues += contracts.validate_against_db(s, records)
        for issue in issues:
            typer.secho(str(issue), fg="red" if issue.severity == "block" else "yellow")
        typer.echo(
            f"{len(params)} cap parameters, {len(scale_rows)} rookie-scale rows, "
            f"{len(min_scale_rows)} minimum-scale rows, "
            f"{len(dead_money_rows)} dead money records, "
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
