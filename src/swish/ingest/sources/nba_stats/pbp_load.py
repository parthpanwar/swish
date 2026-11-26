"""Load one game's play-by-play into ``stats.pbp_events`` and its stints into
``stats.lineup_stints``, with per-game reconciliation against the box score."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import delete, text
from sqlalchemy.orm import Session

from swish.db.models.pbp import LineupStint, PbpEvent
from swish.db.upsert import upsert
from swish.ingest.sources.nba_stats.pbp import (
    Action,
    RotationShift,
    StintError,
    StintResult,
    build_stints,
    game_names,
)

EVENT_COLUMNS = [
    "action_number", "period", "clock_sec", "elapsed_sec", "franchise_id", "nba_person_id",
    "player_id", "location", "action_type", "sub_type", "description", "is_field_goal",
    "shot_result", "shot_value", "shot_distance", "x_legacy", "y_legacy", "score_home",
    "score_away", "quality_flag",
]  # fmt: skip
STINT_COLUMNS = [
    "opp_franchise_id", "period", "start_sec", "end_sec", "player_ids", "opp_player_ids",
    "pts_for", "pts_against", "fga", "fta", "oreb", "tov", "opp_fga", "opp_fta", "opp_oreb",
    "opp_tov", "possessions", "lineup_source", "quality_flag",
]  # fmt: skip


@dataclass
class GameContext:
    game_id: str
    home_team: int  # NBA team ids
    away_team: int
    home_franchise: int
    away_franchise: int
    home_pts: int | None
    away_pts: int | None
    box: dict[str, list[tuple[int, str, str]]]  # side -> (nba person id, first, last)

    @property
    def side_of(self) -> dict[int, str]:
        return {self.home_team: "h", self.away_team: "v"}

    @property
    def roster(self) -> dict[str, set[int]]:
        return {s: {p for p, _, _ in people} for s, people in self.box.items()}


def game_context(session: Session, game_id: str, actions: list[Action]) -> GameContext | None:
    """Teams, final points and box-score participants for one game.

    Sides come from the team logs' ``is_home``. Neutral-site games list both teams as
    visitors, so there we orient by the feed's own 'h'/'v' labels; that only orients the
    stints, and ``stats.games`` still records no home team."""
    logs = session.execute(
        text(
            """
            SELECT f.nba_team_id, t.franchise_id, t.is_home, t.pts
            FROM stats.team_game_logs t JOIN ref.franchises f USING (franchise_id)
            WHERE t.game_id = :g
            """
        ),
        {"g": game_id},
    ).all()
    if len(logs) != 2:
        return None
    by_team = {int(team): (int(fid), pts) for team, fid, _, pts in logs}
    homes = [int(team) for team, _, is_home, _ in logs if is_home]
    if len(homes) == 1:
        home = homes[0]
    else:
        feed = {a.location: a.team_id for a in actions if a.location in ("h", "v") and a.team_id}
        if set(feed) != {"h", "v"} or set(feed.values()) != set(by_team):
            return None
        home = feed["h"]
    away = next(t for t in by_team if t != home)
    ctx = GameContext(
        game_id, home, away, by_team[home][0], by_team[away][0],
        by_team[home][1], by_team[away][1], {"h": [], "v": []},
    )  # fmt: skip
    for fid, person, full in session.execute(
        text(
            """
            SELECT l.franchise_id, m.provider_key::int, p.full_name
            FROM stats.player_game_logs l
            JOIN ref.players p USING (player_id)
            JOIN ref.player_id_map m ON m.player_id = l.player_id AND m.provider = 'nba_stats'
            WHERE l.game_id = :g
            """
        ),
        {"g": game_id},
    ):
        first, _, last = str(full).partition(" ")
        side = "h" if fid == ctx.home_franchise else "v"
        ctx.box[side].append((int(person), first, last or first))
    return ctx


@dataclass
class GameLoadReport:
    game_id: str
    events: int = 0
    stints: int = 0
    lineup_source: str | None = None
    stint_error: str | None = None
    pbp_error: str | None = None  # why inference failed when rotation was used
    score_matches_box: bool | None = None
    unresolved_players: set[int] = field(default_factory=set)

    @property
    def ok(self) -> bool:
        return self.stint_error is None and bool(self.score_matches_box)


def resolve_stints(
    actions: list[Action],
    ctx: GameContext,
    fetch_rotation: Callable[[], list[RotationShift]],
) -> tuple[StintResult | None, GameLoadReport]:
    rep = GameLoadReport(ctx.game_id)
    names = game_names(actions, ctx.side_of, ctx.box)
    try:
        return build_stints(actions, ctx.side_of, ctx.roster, names), rep
    except StintError as exc:
        rep.pbp_error = str(exc)
    try:
        result = build_stints(actions, ctx.side_of, ctx.roster, names, shifts=fetch_rotation())
        return result, rep
    except StintError as exc:
        rep.stint_error = str(exc)
        return None, rep


def load_game(
    session: Session,
    ctx: GameContext,
    actions: list[Action],
    fetch_rotation: Callable[[], list[RotationShift]],
    players: dict[str, int],
    franchises: dict[int, int],
    prov: dict[str, Any],
) -> GameLoadReport:
    result, rep = resolve_stints(actions, ctx, fetch_rotation)
    events = []
    for a in actions:
        team = a.team_id or (a.person_id if a.person_id in franchises else 0)
        pid = players.get(str(a.person_id)) if a.person_id else None
        events.append(
            {
                "game_id": ctx.game_id,
                "action_id": a.action_id,
                "action_number": a.action_number,
                "period": a.period,
                "clock_sec": a.clock_sec,
                "elapsed_sec": a.elapsed_sec,
                "franchise_id": franchises.get(team),
                "nba_person_id": a.person_id or None,
                "player_id": pid,
                "location": a.location or None,
                "action_type": a.action_type or None,
                "sub_type": a.sub_type or None,
                "description": a.description or None,
                "is_field_goal": a.is_field_goal,
                "shot_result": a.shot_result or None,
                "shot_value": a.shot_value,
                "shot_distance": a.shot_distance,
                "x_legacy": a.x_legacy,
                "y_legacy": a.y_legacy,
                "score_home": a.score_home,
                "score_away": a.score_away,
                **prov,
            }
        )
    session.execute(delete(PbpEvent).where(PbpEvent.game_id == ctx.game_id))
    upsert(session, PbpEvent.__table__, events, ["game_id", "action_id"], EVENT_COLUMNS)
    rep.events = len(events)

    session.execute(delete(LineupStint).where(LineupStint.game_id == ctx.game_id))
    if result is None:
        return rep
    rep.lineup_source = result.lineup_source
    rep.score_matches_box = (result.final_score["h"], result.final_score["v"]) == (
        ctx.home_pts,
        ctx.away_pts,
    )
    flag = "ok" if rep.score_matches_box else "suspect"

    def ids(people: frozenset[int]) -> list[int]:
        out = []
        for p in sorted(people):
            pid = players.get(str(p))
            if pid is None:
                rep.unresolved_players.add(p)
            else:
                out.append(pid)
        return out

    rows = []
    sides = {
        "h": (ctx.home_franchise, ctx.away_franchise),
        "v": (ctx.away_franchise, ctx.home_franchise),
    }
    for i, st in enumerate(result.stints, start=1):
        lineups = {"h": ids(st.home), "v": ids(st.away)}
        if len(lineups["h"]) != 5 or len(lineups["v"]) != 5:
            continue
        poss = st.possessions()
        for side, opp in (("h", "v"), ("v", "h")):
            fid, ofid = sides[side]
            rows.append(
                {
                    "game_id": ctx.game_id, "franchise_id": fid, "stint_id": i,
                    "opp_franchise_id": ofid, "period": st.period,
                    "start_sec": st.start_sec, "end_sec": st.end_sec,
                    "player_ids": lineups[side], "opp_player_ids": lineups[opp],
                    "pts_for": st.pts[side], "pts_against": st.pts[opp],
                    "fga": st.fga[side], "fta": st.fta[side], "oreb": st.oreb[side],
                    "tov": st.tov[side], "opp_fga": st.fga[opp], "opp_fta": st.fta[opp],
                    "opp_oreb": st.oreb[opp], "opp_tov": st.tov[opp], "possessions": poss,
                    "lineup_source": result.lineup_source, **prov,
                    # A negative stint total means the feed took back points scored earlier (an
                    # official correction); totals stay right, but the stint split is suspect.
                    "quality_flag": "suspect" if min(st.pts.values()) < 0 else flag,
                }
            )  # fmt: skip
    upsert(
        session, LineupStint.__table__, rows, ["game_id", "franchise_id", "stint_id"],
        STINT_COLUMNS,
    )  # fmt: skip
    rep.stints = len(rows) // 2
    if rep.unresolved_players:
        rep.stint_error = f"unresolved players {sorted(rep.unresolved_players)}"
    return rep


def load_and_record(
    session: Session,
    *,
    game_id: str,
    season_id: int,
    season_type: str,
    actions: list[Action],
    rotation: Callable[[], list[RotationShift]],
    players: dict[str, int],
    franchises: dict[int, int],
    source_id: int,
    run_id: int,
    finalize: bool,
) -> GameLoadReport | None:
    """Load one game's feed (whatever source it came from), record a quality result when its
    stints fail, and set the ``pbp`` watermark (final only if the game is old and passed)."""
    from datetime import UTC, datetime

    from swish.db.models.raw_meta import DataQualityResult, Watermark

    prov = {"source_id": source_id, "ingestion_run_id": run_id, "quality_flag": "ok"}
    gctx = game_context(session, game_id, actions)
    rep = None if gctx is None else load_game(
        session, gctx, actions, rotation, players, franchises, prov
    )  # fmt: skip
    ok = rep is not None and rep.ok
    if not ok:
        error = (
            "no game context (team logs)"
            if rep is None
            else rep.stint_error
            or ("final score differs from box" if rep.score_matches_box is False else None)
        )
        session.add(
            DataQualityResult(
                run_id=run_id, check_name="pbp_stints", table_name="stats.lineup_stints",
                severity="flag", passed=False,
                details={"season_id": season_id, "season_type": season_type, "game_id": game_id,
                         "error": error, "pbp_error": rep.pbp_error if rep else None},
            )
        )  # fmt: skip
    session.merge(
        Watermark(
            source_id=source_id, endpoint="pbp", partition_key=game_id,
            last_success_at=datetime.now(UTC), finalized=finalize and ok,
        )
    )  # fmt: skip
    return rep
