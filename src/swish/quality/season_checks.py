"""Data-quality checks for one loaded season partition (docs/04-ingestion-strategy.md §4.5).

``block`` checks must pass before a season is marked final; ``flag`` checks are recorded and
reported but do not stop the load.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.db.models.raw_meta import DataQualityResult

# Regular-season games per team, where the league played a shortened schedule. 2019-20 was
# suspended mid-season (COVID-19) and teams finished with different totals, so it is not checked.
SCHEDULE_LENGTH = {2011: 66, 2020: 72}
UNEVEN_SCHEDULE = {2019}
RECONCILE_TARGET = 0.999


@dataclass
class CheckResult:
    name: str
    table: str
    severity: str  # block | flag
    passed: bool
    details: dict[str, Any] = field(default_factory=dict)


def _one(session: Session, sql: str, **params: Any) -> Any:
    return session.execute(text(sql), params).one()


def check_games_have_two_team_logs(s: Session, season: int, stype: str) -> CheckResult:
    n_games, bad = _one(
        s,
        """
        SELECT COUNT(*), COUNT(*) FILTER (WHERE n <> 2) FROM (
          SELECT g.game_id, COUNT(t.franchise_id) n FROM stats.games g
          LEFT JOIN stats.team_game_logs t ON t.game_id = g.game_id
          WHERE g.season_id = :s AND g.season_type = :t GROUP BY g.game_id) x
        """,
        s=season,
        t=stype,
    )
    return CheckResult(
        "games_have_two_team_logs", "stats.team_game_logs", "block", bad == 0,
        {"games": n_games, "games_without_two_team_rows": bad},
    )  # fmt: skip


def check_team_points_reconcile(s: Session, season: int, stype: str) -> CheckResult:
    """Sum of player points in each team-game equals the team's points."""
    checked, mismatched = _one(
        s,
        """
        SELECT COUNT(*), COUNT(*) FILTER (WHERE t.pts IS DISTINCT FROM p.pts) FROM (
          SELECT pgl.game_id, pgl.franchise_id, SUM(pgl.pts) pts FROM stats.player_game_logs pgl
          JOIN stats.games g ON g.game_id = pgl.game_id
          WHERE g.season_id = :s AND g.season_type = :t
          GROUP BY pgl.game_id, pgl.franchise_id) p
        JOIN stats.team_game_logs t
          ON t.game_id = p.game_id AND t.franchise_id = p.franchise_id
        """,
        s=season,
        t=stype,
    )
    rate = 1.0 - mismatched / checked if checked else 0.0
    return CheckResult(
        "team_points_equal_player_points", "stats.player_game_logs", "block",
        checked > 0 and rate >= RECONCILE_TARGET,
        {"team_games": checked, "mismatched": mismatched, "match_rate": round(rate, 5),
         "target": RECONCILE_TARGET},
    )  # fmt: skip


def check_season_totals_reconcile(s: Session, season: int, stype: str) -> CheckResult:
    """NBA's all-teams season row vs the sum of that player's game logs (points and games)."""
    checked, pts_bad, gp_bad, examples = _one(
        s,
        """
        WITH logs AS (
          SELECT player_id, SUM(pts) pts, SUM(gp) gp FROM stats.player_season_stats
          WHERE season_id = :s AND season_type = :t AND franchise_id IS NOT NULL
          GROUP BY player_id),
        tot AS (
          SELECT player_id, pts, gp FROM stats.player_season_stats
          WHERE season_id = :s AND season_type = :t AND franchise_id IS NULL)
        SELECT COUNT(*),
               COUNT(*) FILTER (WHERE tot.pts IS DISTINCT FROM logs.pts),
               COUNT(*) FILTER (WHERE tot.gp IS DISTINCT FROM logs.gp),
               (ARRAY_AGG(tot.player_id) FILTER (
                  WHERE tot.pts IS DISTINCT FROM logs.pts OR tot.gp IS DISTINCT FROM logs.gp))[1:5]
        FROM tot FULL JOIN logs USING (player_id)
        """,
        s=season,
        t=stype,
    )
    bad = max(pts_bad, gp_bad)
    rate = 1.0 - bad / checked if checked else 0.0
    return CheckResult(
        "season_totals_equal_game_log_sums", "stats.player_season_stats", "flag",
        checked > 0 and rate >= RECONCILE_TARGET,
        {"players": checked, "points_mismatched": pts_bad, "games_mismatched": gp_bad,
         "match_rate": round(rate, 5), "example_player_ids": examples or []},
    )  # fmt: skip


def check_games_per_team(
    s: Session, season: int, stype: str, current_season: int
) -> CheckResult | None:
    if stype != "regular" or season >= current_season or season in UNEVEN_SCHEDULE:
        return None
    expected = SCHEDULE_LENGTH.get(season, 82)
    rows = s.execute(
        text(
            """
            SELECT t.franchise_id, COUNT(*) FILTER (WHERE g.was_played),
                   COUNT(*) FILTER (WHERE NOT g.was_played)
            FROM stats.team_game_logs t
            JOIN stats.games g ON g.game_id = t.game_id
            WHERE g.season_id = :s AND g.season_type = 'regular' GROUP BY t.franchise_id
            """
        ),
        {"s": season},
    ).all()
    # A team may be short only by games that were scheduled but never played.
    off = {int(f): int(n) for f, n, unplayed in rows if n + unplayed != expected}
    short = {int(f): int(n) for f, n, unplayed in rows if unplayed}
    return CheckResult(
        "games_per_team",
        "stats.team_game_logs",
        "block",
        len(rows) == 30 and not off,
        {
            "teams": len(rows),
            "expected_games": expected,
            "teams_off": off,
            "played_fewer_due_to_unplayed_games": short,
        },
    )  # fmt: skip


def check_unresolved(s: Session, unresolved: set[str], unknown_teams: set[int]) -> CheckResult:
    return CheckResult(
        "all_ids_resolved", "ref.player_id_map", "block", not unresolved and not unknown_teams,
        {"unresolved_players": sorted(unresolved), "unknown_teams": sorted(unknown_teams)},
    )  # fmt: skip


def run_season_checks(
    session: Session,
    season: int,
    stype: str,
    current_season: int,
    unresolved: set[str],
    unknown_teams: set[int],
    run_id: int | None,
) -> list[CheckResult]:
    results = [
        check_games_have_two_team_logs(session, season, stype),
        check_team_points_reconcile(session, season, stype),
        check_season_totals_reconcile(session, season, stype),
        check_unresolved(session, unresolved, unknown_teams),
    ]
    per_team = check_games_per_team(session, season, stype, current_season)
    if per_team is not None:
        results.append(per_team)
    for r in results:
        session.add(
            DataQualityResult(
                run_id=run_id,
                check_name=r.name,
                table_name=r.table,
                severity=r.severity,
                passed=r.passed,
                details={"season_id": season, "season_type": stype, **r.details},
            )
        )
    return results
