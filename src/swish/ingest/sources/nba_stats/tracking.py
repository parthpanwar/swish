"""Load tracking, hustle and shot-zone families into their typed tables.

Coverage rule (docs/02-data-sources.md §2.2): NBA Stats returns 0 rather than null for
seasons before a metric existed. Every metric is stored as NULL before its probed first season
(``ref.metric_coverage_summary``, regular season), and seasons before a family's first season are
not requested at all. A 0 on or after the first season is a real zero.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.db.models.tracking import BY_FAMILY, TABLES, FamilySpec
from swish.db.upsert import UpsertResult, upsert
from swish.ingest.sources.nba_stats.coverage import (
    CONTEXT_COLUMNS,
    NON_METRIC_COLUMNS,
    ProbeTarget,
    default_targets,
)
from swish.ingest.sources.nba_stats.resultsets import parse_result_sets, require_columns
from swish.ingest.sources.nba_stats.season import clean
from swish.ingest.transport import RequestSpec

PROVIDER = "nba_stats"

# A family-season is "suspect" when the median player was tracked in fewer than this share of
# the games they played (box score). Example: 2015-16 regular-season hustle covers at most 2
# games per player, a pilot sample rather than a season.
COMPLETENESS_THRESHOLD = 0.5


def target(family: str) -> ProbeTarget:
    return next(t for t in default_targets() if t.family == family)


def request(family: str, season_id: int, season_type: str, *, finalized: bool) -> RequestSpec:
    """Same parameters as the coverage probe, so finalised seasons reuse its cached responses."""
    spec = target(family).request(season_id, season_type)
    return RequestSpec(spec.endpoint, spec.params, partition=spec.partition, reuse_cache=finalized)


def metric_key(spec: FamilySpec, column: str) -> str:
    return f"nba_stats.{spec.family}.{column.lower()}"


def first_seasons(session: Session) -> dict[str, int | None]:
    """metric_key -> first regular season with non-zero data (None if never observed)."""
    rows = session.execute(
        text(
            "SELECT metric_key, first_season_id FROM ref.metric_coverage_summary "
            "WHERE season_type = 'regular'"
        )
    )
    return {k: v for k, v in rows}


def family_first_season(spec: FamilySpec, firsts: dict[str, int | None]) -> int | None:
    seasons = [firsts.get(metric_key(spec, c)) for c in spec.columns]
    known = [s for s in seasons if s is not None]
    return min(known) if known else None


@dataclass
class FamilyLoadReport:
    family: str
    season_id: int
    season_type: str
    rows: UpsertResult = field(default_factory=UpsertResult)
    masked_metrics: list[str] = field(default_factory=list)  # set to NULL (pre-coverage)
    unresolved_players: set[str] = field(default_factory=set)
    unexpected_columns: list[str] = field(default_factory=list)
    completeness: float | None = None  # median of tracked games / box-score games played

    @property
    def suspect(self) -> bool:
        return self.completeness is not None and self.completeness < COMPLETENESS_THRESHOLD


def parse(doc: dict[str, Any], spec: FamilySpec) -> tuple[pd.DataFrame, list[str]]:
    df = next(iter(parse_result_sets(doc).values()))
    require_columns(df, {"PLAYER_ID", *spec.columns}, spec.family)
    ignored = NON_METRIC_COLUMNS | CONTEXT_COLUMNS | {"STL", "BLK"}
    if spec.family == "tracking_defense":
        ignored = ignored | {"DREB"}
    extra = [c for c in df.columns if c not in spec.columns and c not in ignored]
    return df, extra


def load_family(
    session: Session,
    spec: FamilySpec,
    season_id: int,
    season_type: str,
    df: pd.DataFrame,
    firsts: dict[str, int | None],
    players: dict[str, int],
    source_id: int,
    run_id: int | None,
) -> FamilyLoadReport:
    report = FamilyLoadReport(spec.family, season_id, season_type)
    masked = {
        c for c in spec.columns
        if (first := firsts.get(metric_key(spec, c))) is None or season_id < first
    }  # fmt: skip
    report.masked_metrics = sorted(c.lower() for c in masked)
    report.completeness = completeness(session, df, season_id, season_type, players)
    flag = "suspect" if report.suspect else "ok"
    rows = []
    for rec in df.to_dict("records"):
        key = str(int(rec["PLAYER_ID"]))
        pid = players.get(key)
        if pid is None:
            report.unresolved_players.add(key)
            continue
        values = {c.lower(): None if c in masked else clean(rec[c]) for c in spec.columns}
        rows.append(
            {
                "player_id": pid,
                "season_id": season_id,
                "season_type": season_type,
                **values,
                "source_id": source_id,
                "ingestion_run_id": run_id,
                "quality_flag": flag,
            }
        )
    report.rows = upsert(
        session,
        TABLES[spec.family],
        rows,
        ["player_id", "season_id", "season_type"],
        [*(c.lower() for c in spec.columns), "quality_flag"],
    )
    return report


def completeness(
    session: Session,
    df: pd.DataFrame,
    season_id: int,
    season_type: str,
    players: dict[str, int],
) -> float | None:
    """Median over players of (games in this family) / (games played in the box score)."""
    games_col = "G" if "G" in df.columns else "GP" if "GP" in df.columns else None
    if games_col is None or df.empty:
        return None
    box = {
        pid: gp
        for pid, gp in session.execute(
            text(
                "SELECT player_id, gp FROM stats.player_season_stats WHERE season_id = :s "
                "AND season_type = :t AND franchise_id IS NULL AND gp > 0"
            ),
            {"s": season_id, "t": season_type},
        )
    }
    ratios = []
    for person, games in zip(df["PLAYER_ID"], df[games_col], strict=True):
        pid = players.get(str(int(person)))
        if pid in box and pd.notna(games):
            ratios.append(min(float(games) / box[pid], 1.0))
    return float(pd.Series(ratios).median()) if ratios else None


__all__ = ["BY_FAMILY", "FamilyLoadReport", "family_first_season", "first_seasons", "load_family"]
