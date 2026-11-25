"""Coverage probe: ask each NBA Stats endpoint family for each season and record which metrics
actually come back. Downstream code must not assume a metric exists before its probed first
season (docs/02-data-sources.md §2.2)."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from nba_api.stats.endpoints import (
    leaguedashplayershotlocations,
    leaguedashplayerstats,
    leaguedashptstats,
    leaguehustlestatsplayer,
)
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from swish.db.models.ref import MetricCatalog, MetricCoverage
from swish.ingest.errors import FetchError, RetryableError, SchemaDriftError
from swish.ingest.fingerprint import request_fingerprint
from swish.ingest.framework import RunHandle
from swish.ingest.rawstore import RawStore
from swish.ingest.sources.nba_stats.resultsets import parse_result_sets
from swish.ingest.sources.nba_stats.transport import endpoint_request
from swish.ingest.transport import RequestSpec
from swish.seasons import SEASON_TYPES, season_label

log = logging.getLogger(__name__)

WRITE_BATCH = 1000  # rows per INSERT; 8 columns x 1000 stays far below Postgres's parameter cap
UPDATE_COLUMNS = (
    "n_rows",
    "n_nonnull",
    "n_nonzero",
    "pct_nonnull",
    "probed_at",
    "ingestion_run_id",
)

# Identifier and label columns are not metrics; *_RANK columns are derived league ranks.
NON_METRIC_COLUMNS = frozenset(
    {
        "PLAYER_ID",
        "PLAYER_NAME",
        "NICKNAME",
        "TEAM_ID",
        "TEAM_ABBREVIATION",
        "TEAM_NAME",
        "PLAYER_LAST_TEAM_ID",
        "PLAYER_LAST_TEAM_ABBREVIATION",
        "CFID",
        "CFPARAMS",
    }
)


# Box-score context columns that every player endpoint repeats. They are real metrics only for
# the box-score family; elsewhere they say nothing about whether that family's data exists.
CONTEXT_COLUMNS = frozenset({"GP", "G", "W", "L", "W_PCT", "MIN", "AGE"})
BOX_FAMILY = "player_base"


@dataclass(frozen=True)
class ProbeTarget:
    family: str
    endpoint_cls: Any
    kwargs: dict[str, Any] = field(default_factory=dict)

    def request(self, season_id: int, season_type: str) -> RequestSpec:
        endpoint, params = endpoint_request(
            self.endpoint_cls,
            season=season_label(season_id),
            season_type_all_star=SEASON_TYPES[season_type],
            **self.kwargs,
        )
        return RequestSpec(endpoint, params, partition=f"{season_id}_{season_type}")


def default_targets() -> list[ProbeTarget]:
    targets = [
        ProbeTarget(
            f"player_{m.lower()}",
            leaguedashplayerstats.LeagueDashPlayerStats,
            {"measure_type_detailed_defense": m},
        )
        for m in ("Base", "Advanced", "Misc", "Scoring", "Usage", "Defense")
    ]
    targets += [
        ProbeTarget(
            f"tracking_{m.lower()}",
            leaguedashptstats.LeagueDashPtStats,
            {"pt_measure_type": m, "player_or_team": "Player"},
        )
        for m in (
            "Drives",
            "Passing",
            "Possessions",
            "CatchShoot",
            "PullUpShot",
            "Rebounding",
            "Defense",
            "SpeedDistance",
        )
    ]
    targets.append(ProbeTarget("hustle", leaguehustlestatsplayer.LeagueHustleStatsPlayer))
    targets.append(
        ProbeTarget(
            "shot_locations",
            leaguedashplayershotlocations.LeagueDashPlayerShotLocations,
            {"distance_range": "By Zone"},
        )
    )
    return targets


@dataclass(frozen=True)
class CoverageRecord:
    metric_key: str
    family: str
    season_id: int
    season_type: str
    n_rows: int
    n_nonnull: int
    # Non-null and non-zero (or non-empty). Some endpoints return 0, not null, for seasons
    # before the metric existed (e.g. catch-and-shoot before 2013-14), so this is the signal
    # that a season actually has the metric.
    n_nonzero: int | None = None

    @property
    def pct_nonnull(self) -> float:
        return self.n_nonnull / self.n_rows if self.n_rows else 0.0


def _informative(col: pd.Series) -> int:
    present = col.notna()
    if pd.api.types.is_numeric_dtype(col):
        return int((present & (col.fillna(0) != 0)).sum())
    return int((present & (col.astype(str).str.strip() != "")).sum())


def summarize(
    df: pd.DataFrame, family: str, season_id: int, season_type: str
) -> list[CoverageRecord]:
    out = []
    for col in df.columns:
        if col in NON_METRIC_COLUMNS or col.endswith("_RANK"):
            continue
        if family != BOX_FAMILY and col in CONTEXT_COLUMNS:
            continue
        out.append(
            CoverageRecord(
                metric_key=f"nba_stats.{family}.{col.lower()}",
                family=family,
                season_id=season_id,
                season_type=season_type,
                n_rows=len(df),
                n_nonnull=int(df[col].notna().sum()),
                n_nonzero=_informative(df[col]),
            )
        )
    return out


def records_from_doc(
    doc: dict[str, Any], target: ProbeTarget, season_id: int, season_type: str
) -> tuple[list[CoverageRecord], int]:
    frames = parse_result_sets(doc)
    # Player endpoints return one primary result set; take the first.
    df = next(iter(frames.values()))
    return summarize(df, target.family, season_id, season_type), len(df)


def request_index(
    targets: list[ProbeTarget], seasons: list[int], season_types: tuple[str, ...]
) -> dict[str, tuple[ProbeTarget, int, str]]:
    """Map request fingerprint -> (target, season, season type), for replaying stored payloads."""
    index = {}
    for t in targets:
        for season_id in seasons:
            for season_type in season_types:
                spec = t.request(season_id, season_type)
                fp = request_fingerprint("nba_stats", spec.endpoint, spec.params)
                index[fp] = (t, season_id, season_type)
    return index


def replay(
    payloads: Iterable[tuple[str, str]],
    store: RawStore,
    index: dict[str, tuple[ProbeTarget, int, str]],
) -> ProbeResult:
    """Rebuild coverage from stored raw payloads (fingerprint, storage path); no network."""
    result = ProbeResult()
    for fingerprint, path in payloads:
        if fingerprint not in index:
            raise LookupError(f"payload {fingerprint[:12]} does not match any probe request")
        target, season_id, season_type = index[fingerprint]
        doc = json.loads(store.get(Path(path)))
        try:
            recs, _ = records_from_doc(doc, target, season_id, season_type)
        except SchemaDriftError as exc:
            result.errors.append((target.family, season_id, season_type, str(exc)))
            continue
        result.records.extend(recs)
    return result


@dataclass
class ProbeResult:
    records: list[CoverageRecord] = field(default_factory=list)
    errors: list[tuple[str, int, str, str]] = field(default_factory=list)  # family, season, type


def probe(
    handle: RunHandle,
    targets: list[ProbeTarget],
    seasons: list[int],
    season_types: tuple[str, ...] = ("regular",),
) -> ProbeResult:
    """Run the probe. A request that fails permanently is recorded and skipped; a block or an
    open circuit stops the whole probe (those errors propagate)."""
    result = ProbeResult()
    for target in targets:
        for season_id in seasons:
            for season_type in season_types:
                spec = target.request(season_id, season_type)
                try:
                    payload = handle.fetch(spec)
                    recs, n_rows = records_from_doc(payload.json(), target, season_id, season_type)
                except (FetchError, RetryableError, SchemaDriftError) as exc:
                    log.warning(
                        "probe %s %s %s failed: %s", target.family, season_id, season_type, exc
                    )
                    result.errors.append((target.family, season_id, season_type, str(exc)))
                    continue
                result.records.extend(recs)
                handle.add_rows(n_rows)
    return result


def write_coverage(
    session: Session,
    records: list[CoverageRecord],
    source_id: int,
    run_id: int | None,
    *,
    replace_families: bool = False,
) -> None:
    """Upsert coverage. With ``replace_families``, first delete existing coverage and catalog
    rows for the families being written, so metrics no longer produced do not linger."""
    if not records:
        return
    if replace_families:
        prefixes = sorted({f"nba_stats.{r.family}." for r in records})
        for prefix in prefixes:
            session.execute(
                delete(MetricCoverage).where(MetricCoverage.metric_key.startswith(prefix))
            )
            session.execute(
                delete(MetricCatalog).where(MetricCatalog.metric_key.startswith(prefix))
            )
    catalog_rows = {
        r.metric_key: {"metric_key": r.metric_key, "family": r.family, "source_id": source_id}
        for r in records
    }
    catalog = list(catalog_rows.values())
    for start in range(0, len(catalog), WRITE_BATCH):
        session.execute(
            insert(MetricCatalog)
            .values(catalog[start : start + WRITE_BATCH])
            .on_conflict_do_nothing()
        )
    now = datetime.now(UTC)
    rows = [
        {
            "metric_key": r.metric_key,
            "season_id": r.season_id,
            "season_type": r.season_type,
            "n_rows": r.n_rows,
            "n_nonnull": r.n_nonnull,
            "n_nonzero": r.n_nonzero,
            "pct_nonnull": round(r.pct_nonnull, 5),
            "probed_at": now,
            "ingestion_run_id": run_id,
        }
        for r in records
    ]
    # Postgres allows at most 65,535 bind parameters per statement, so write in batches.
    for start in range(0, len(rows), WRITE_BATCH):
        stmt = insert(MetricCoverage).values(rows[start : start + WRITE_BATCH])
        session.execute(
            stmt.on_conflict_do_update(
                index_elements=["metric_key", "season_id", "season_type"],
                set_={c: stmt.excluded[c] for c in UPDATE_COLUMNS},
            )
        )
