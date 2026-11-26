"""Data-health report: what is loaded, what passed, what is explained, and the Phase 2 exit
criteria (docs/06-mvp-and-roadmap.md §6.2). Rendered by ``swish health`` to a static page.

Every number here is computed from the database at render time; nothing is typed in by hand.
Flagged checks are "explained" only when they match a documented source quirk below.
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

# Known source quirks (docs/04-ingestion-strategy.md §4.8). Keyed by (check, season, type).
EXPLAINED: dict[tuple[str, int, str], str] = {
    ("tracking_completeness", 2015, "regular"): (
        "2015-16 regular-season hustle is a pilot sample (≤2 games per player); rows are "
        "flagged 'suspect'."
    ),
    ("season_totals_equal_game_log_sums", 2022, "regular"): (
        "One-point totals-vs-logs mismatch in the source (docs §4.8)."
    ),
    ("matchups_completeness", 2016, "regular"): (
        "2016-17 defensive matchups are a partial sample (3,515 pairs vs 123k-142k in full "
        "seasons); rows are flagged 'suspect'."
    ),
    ("matchups_completeness", 2016, "playoffs"): (
        "2016-17 playoff matchups are a partial sample (171 pairs vs 3.8k-4.6k in full "
        "postseasons); rows are flagged 'suspect'."
    ),
    ("season_totals_equal_game_log_sums", 2021, "playoffs"): (
        "The player game log lists a 0-minute row (Markieff Morris, game 0042100105) that the "
        "season total does not count as a game played (docs §4.8)."
    ),
}
RECONCILE_TARGET = 0.999
PBP_GAME_EXPLANATION = (
    "This game's feed can't be rebuilt into consistent lineups (substitutions contradict the "
    "lineup and gamerotation disagrees), or its stint points differ from the box score; its "
    "events are kept, its stints are absent or flagged suspect. Counted in the stint-coverage "
    "criterion (target >= 99% of games)."
)
STINT_TARGET = 0.99  # SWISH target, not a blueprint criterion: some feeds cannot be rebuilt


@dataclass
class Criterion:
    name: str
    passed: bool
    detail: str


@dataclass
class HealthReport:
    generated_at: datetime
    seasons: list[dict[str, Any]] = field(default_factory=list)
    detail_tables: list[dict[str, Any]] = field(default_factory=list)
    failures: list[dict[str, Any]] = field(default_factory=list)
    runs: list[dict[str, Any]] = field(default_factory=list)
    pending_ids: int = 0
    criteria: list[Criterion] = field(default_factory=list)


def _rows(session: Session, sql: str, **params: Any) -> list[dict[str, Any]]:
    return [dict(r._mapping) for r in session.execute(text(sql), params)]


SEASON_SQL = """
WITH g AS (
  SELECT season_id, season_type, COUNT(*) FILTER (WHERE was_played) AS games
  FROM stats.games GROUP BY 1, 2
), pts AS (
  SELECT g.season_id, g.season_type,
         COUNT(*) AS team_games,
         COUNT(*) FILTER (WHERE t.pts = p.pts) AS team_games_reconciled
  FROM stats.team_game_logs t
  JOIN stats.games g USING (game_id)
  JOIN (SELECT game_id, franchise_id, SUM(pts) AS pts FROM stats.player_game_logs
        GROUP BY 1, 2) p USING (game_id, franchise_id)
  WHERE g.was_played GROUP BY 1, 2
), pbp AS (
  SELECT g.season_id, g.season_type, COUNT(DISTINCT e.game_id) AS pbp_games
  FROM stats.pbp_events e JOIN stats.games g USING (game_id) GROUP BY 1, 2
), st AS (
  SELECT g.season_id, g.season_type, COUNT(DISTINCT s.game_id) AS stint_games,
         COUNT(DISTINCT s.game_id) FILTER (WHERE s.lineup_source = 'rotation') AS via_rotation,
         COUNT(DISTINCT s.game_id) FILTER (WHERE s.quality_flag <> 'ok') AS stint_suspect
  FROM stats.lineup_stints s JOIN stats.games g USING (game_id) GROUP BY 1, 2
)
SELECT g.season_id, g.season_type, g.games,
       COALESCE(pts.team_games, 0) AS team_games,
       COALESCE(pts.team_games_reconciled, 0) AS team_games_reconciled,
       COALESCE(pbp.pbp_games, 0) AS pbp_games,
       COALESCE(st.stint_games, 0) AS stint_games,
       COALESCE(st.via_rotation, 0) AS via_rotation,
       COALESCE(st.stint_suspect, 0) AS stint_suspect
FROM g LEFT JOIN pts USING (season_id, season_type)
LEFT JOIN pbp USING (season_id, season_type)
LEFT JOIN st USING (season_id, season_type)
ORDER BY g.season_id, g.season_type
"""

DETAIL_TABLES = (
    ("stats.player_play_types", "Synergy play types"),
    ("stats.defensive_matchups", "Defensive matchups"),
    ("stats.player_hustle", "Hustle"),
    ("stats.player_tracking_drives", "Tracking (drives, representative family)"),
)

LATEST_FAILURES_SQL = """
SELECT DISTINCT ON (check_name, details->>'season_id', details->>'season_type',
                    details->>'game_id', details->>'family')
       check_name, severity, passed, table_name, details, created_at
FROM raw_meta.data_quality_results q
-- Game-level play-by-play results are only written on failure; a game that later loaded
-- cleanly (finished watermark) no longer has an open failure.
WHERE NOT (q.check_name IN ('pbp_stints', 'pbp_fetch') AND EXISTS (
    SELECT 1 FROM raw_meta.watermarks w
    WHERE w.endpoint = 'pbp' AND w.partition_key = q.details->>'game_id' AND w.finalized))
ORDER BY check_name, details->>'season_id', details->>'season_type', details->>'game_id',
         details->>'family', created_at DESC
"""


def collect(session: Session, now: datetime | None = None) -> HealthReport:
    rep = HealthReport(generated_at=now or datetime.now(UTC))
    rep.seasons = _rows(session, SEASON_SQL)
    for table, label in DETAIL_TABLES:
        rows = _rows(
            session,
            f"SELECT season_id, season_type, COUNT(*) AS n, "
            f"COUNT(*) FILTER (WHERE quality_flag <> 'ok') AS flagged "
            f"FROM {table} GROUP BY 1, 2 ORDER BY 1, 2",
        )
        rep.detail_tables.append({"table": table, "label": label, "rows": rows})
    latest = _rows(session, LATEST_FAILURES_SQL)
    for r in latest:
        if r["passed"]:
            continue
        d = r["details"] or {}
        key = (r["check_name"], int(d.get("season_id", -1)), str(d.get("season_type", "")))
        r["explained"] = EXPLAINED.get(key) or (
            PBP_GAME_EXPLANATION if r["check_name"] == "pbp_stints" else None
        )
        rep.failures.append(r)
    rep.runs = _rows(
        session,
        """
        SELECT DISTINCT ON (job) job, status, partition_key, n_requests, n_rows, error,
               started_at, finished_at
        FROM raw_meta.ingestion_runs ORDER BY job, started_at DESC
        """,
    )
    rep.pending_ids = int(
        session.execute(
            text("SELECT COUNT(*) FROM ref.id_match_queue WHERE status = 'pending'")
        ).scalar_one()
    )
    rep.criteria = criteria(session, rep)
    return rep


def criteria(session: Session, rep: HealthReport) -> list[Criterion]:
    played = [s for s in rep.seasons if s["season_id"] >= 2010]
    games = sum(s["games"] for s in played)
    pbp = sum(s["stint_games"] for s in played)
    team_games = sum(s["team_games"] for s in played)
    reconciled = sum(s["team_games_reconciled"] for s in played)
    rate = reconciled / team_games if team_games else 0.0
    blocking = [f for f in rep.failures if f["severity"] == "block"]
    unexplained = [f for f in rep.failures if f["severity"] != "block" and not f["explained"]]
    rotation_unresolved = int(
        session.execute(
            text(
                """
                SELECT COUNT(*) FROM ref.id_match_queue q
                WHERE q.status = 'pending' AND q.provider = 'nba_stats'
                """
            )
        ).scalar_one()
    )
    events = sum(s["pbp_games"] for s in played)
    return [
        Criterion(
            "Full backfill 2010-2026 (season stats and play-by-play)",
            games > 0 and events == games,
            f"{events:,} of {games:,} played games have play-by-play ({events / games:.1%})"
            if games
            else "no games loaded",
        ),
        Criterion(
            f"Lineup stints for ≥ {STINT_TARGET:.0%} of games",
            games > 0 and pbp / games >= STINT_TARGET,
            f"{pbp:,} of {games:,} played games ({pbp / games:.1%})" if games else "no games",
        ),
        Criterion(
            "All data-quality checks green or explained",
            not blocking and not unexplained,
            f"{len(blocking)} blocking failures, {len(unexplained)} unexplained flags, "
            f"{sum(1 for f in rep.failures if f['explained'])} explained flags",
        ),
        Criterion(
            "Points reconcile in ≥ 99.9% of games",
            rate >= RECONCILE_TARGET,
            f"{reconciled:,} of {team_games:,} team-games ({rate:.3%})",
        ),
        Criterion(
            "Zero unresolved player IDs",
            rotation_unresolved == 0,
            f"{rotation_unresolved} pending in ref.id_match_queue",
        ),
    ]


# ---------------------------------------------------------------- rendering

CSS = """
:root { --bg:#f6f1e7; --ink:#1f1b16; --muted:#6b6257; --card:#fffdf8; --line:#d9cfbf;
        --ok:#2f6b3a; --bad:#a3322a; --warn:#8a5a00; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#17140f; --ink:#efe8dc; --muted:#a89f92; --card:#211d17; --line:#3a332a;
          --ok:#7cc48a; --bad:#f08a80; --warn:#e2b45c; }
}
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
       font: 15px/1.5 ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }
main { max-width: 1100px; margin: 0 auto; padding: 32px 16px 64px; }
h1 { font: 700 28px/1.2 Georgia, serif; margin: 0 0 4px; }
h2 { font: 700 18px/1.3 Georgia, serif; margin: 36px 0 10px; }
.muted { color: var(--muted); }
.card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px;
        overflow-x:auto; }
table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
th, td { text-align:left; padding:6px 10px; border-bottom:1px solid var(--line);
         white-space:nowrap; }
th { font-weight:600; color:var(--muted); font-size:13px; }
td.num, th.num { text-align:right; }
.ok { color: var(--ok); font-weight:600; } .bad { color: var(--bad); font-weight:600; }
.warn { color: var(--warn); font-weight:600; }
ul.criteria { list-style:none; padding:0; margin:0; }
ul.criteria li { padding:8px 0; border-bottom:1px solid var(--line); }
code { font-size: 13px; }
"""


def _e(v: Any) -> str:
    return html.escape("" if v is None else str(v))


def _table(headers: list[str], rows: list[list[str]], nums: set[int]) -> str:
    head = "".join(
        f'<th class="{"num" if i in nums else ""}">{_e(h)}</th>' for i, h in enumerate(headers)
    )
    body = "".join(
        "<tr>"
        + "".join(f'<td class="{"num" if i in nums else ""}">{c}</td>' for i, c in enumerate(r))
        + "</tr>"
        for r in rows
    )
    table = f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"
    return f'<div class="card">{table}</div>'


def _status(status: str) -> str:
    return f"<span class='{'ok' if status == 'success' else 'bad'}'>{_e(status)}</span>"


def render_html(rep: HealthReport) -> str:
    parts = [
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width, initial-scale=1'>",
        f"<title>SWISH data health</title><style>{CSS}</style></head><body><main>",
        "<h1>SWISH data health</h1>",
        f"<p class='muted'>Generated {_e(rep.generated_at.strftime('%Y-%m-%d %H:%M UTC'))} "
        "from the <code>swish</code> database by <code>swish health</code>.</p>",
        "<h2>Phase 2 exit criteria</h2><div class='card'><ul class='criteria'>",
    ]
    for c in rep.criteria:
        mark = "<span class='ok'>met</span>" if c.passed else "<span class='bad'>not yet</span>"
        parts.append(f"<li>{mark} · {_e(c.name)} <span class='muted'>({_e(c.detail)})</span></li>")
    parts.append("</ul></div>")

    parts.append("<h2>Seasons</h2>")
    rows = []
    for s in rep.seasons:
        rate = s["team_games_reconciled"] / s["team_games"] if s["team_games"] else 0
        cov = s["stint_games"] / s["games"] if s["games"] else 0
        cls = "ok" if cov >= 0.999 else ("warn" if cov > 0 else "bad")
        rows.append(
            [
                _e(s["season_id"]), _e(s["season_type"]), f"{s['games']:,}",
                f"<span class='{'ok' if rate >= RECONCILE_TARGET else 'bad'}'>{rate:.2%}</span>",
                f"{s['pbp_games']:,}", f"<span class='{cls}'>{cov:.1%}</span>",
                f"{s['via_rotation']:,}", f"{s['stint_suspect']:,}",
            ]
        )  # fmt: skip
    parts.append(
        _table(
            [
                "Season",
                "Type",
                "Games",
                "Points reconcile",
                "PBP games",
                "Stint coverage",
                "Via gamerotation",
                "Suspect stints",
            ],
            rows,
            {2, 3, 4, 5, 6, 7},
        )
    )

    for t in rep.detail_tables:
        parts.append(
            f"<h2>{_e(t['label'])} <span class='muted'><code>{_e(t['table'])}</code></span></h2>"
        )
        if not t["rows"]:
            parts.append("<p class='muted'>No rows loaded.</p>")
            continue
        parts.append(
            _table(
                ["Season", "Type", "Rows", "Flagged"],
                [
                    [
                        _e(r["season_id"]),
                        _e(r["season_type"]),
                        f"{r['n']:,}",
                        f"<span class='{'warn' if r['flagged'] else ''}'>{r['flagged']:,}</span>",
                    ]
                    for r in t["rows"]
                ],
                {2, 3},
            )
        )

    parts.append("<h2>Failed checks (latest result per check)</h2>")
    if not rep.failures:
        parts.append("<p class='ok'>None.</p>")
    else:
        rows = []
        for f in rep.failures:
            d = f["details"] or {}
            where = " ".join(
                str(d[k]) for k in ("season_id", "season_type", "family", "game_id") if d.get(k)
            )
            status = (
                "<span class='warn'>explained</span>" if f["explained"]
                else "<span class='bad'>BLOCK</span>" if f["severity"] == "block"
                else "<span class='bad'>unexplained</span>"
            )  # fmt: skip
            note = f["explained"] or d.get("error") or ""
            rows.append([status, _e(f["check_name"]), _e(where), _e(note)])
        parts.append(_table(["Status", "Check", "Where", "Note"], rows, set()))

    parts.append("<h2>Latest run per job</h2>")
    parts.append(
        _table(
            ["Job", "Status", "Partition", "Requests", "Rows", "Finished"],
            [
                [
                    _e(r["job"]),
                    _status(r["status"]),
                    _e(r["partition_key"]),
                    f"{r['n_requests']:,}",
                    f"{r['n_rows']:,}",
                    _e(
                        r["finished_at"].strftime("%Y-%m-%d %H:%M")
                        if r["finished_at"]
                        else "running"
                    ),
                ]
                for r in rep.runs
            ],
            {3, 4},
        )
    )
    parts.append(
        f"<p class='muted'>Identity review queue: {rep.pending_ids} pending.</p>"
        "</main></body></html>"
    )
    return "".join(parts)
