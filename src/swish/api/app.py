"""SWISH API (read-only). Serves only what is in the database; nothing is computed from
memory or filled in. Run locally:

    uv run uvicorn swish.api.app:app --reload --port 8000
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.api import schemas
from swish.cli import default_current_season
from swish.db.engine import session_factory
from swish.finance.payroll import OBSERVED, team_payroll
from swish.finance.payroll import Payroll as PayrollData
from swish.seasons import season_label

app = FastAPI(title="SWISH API", version="0.1.0", docs_url="/docs")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

EXCLUDES = ["incentive bonuses (not modelled)", "exceptions available (not modelled)"]


def get_session() -> Iterator[Session]:
    with session_factory().begin() as s:
        yield s


SessionDep = Annotated[Session, Depends(get_session)]


def _kind(method: str | None, estimate: int | None) -> schemas.ValueKind:
    if estimate is None:
        return "missing"
    return "observed" if method in OBSERVED else "assumed"


def _threshold_status(
    value: int, low: int, high: int, missing: int
) -> Literal["below", "above", "uncertain", "unknown"]:
    if missing:
        return "unknown"
    if high < value:
        return "below"
    if low > value:
        return "above"
    return "uncertain"


def _season_teams(session: Session, season_id: int) -> list[tuple[str, str]]:
    """The team names in use in a season (one per franchise)."""
    return [
        (str(a), str(n))
        for a, n in session.execute(
            text(
                "SELECT abbreviation, name FROM ref.teams "
                "WHERE :s BETWEEN first_season_id AND last_season_id ORDER BY abbreviation"
            ),
            {"s": season_id},
        )
    ]


def _thresholds(p: PayrollData) -> list[schemas.Threshold]:
    low, high = p.total("low"), p.total("high")
    return [
        schemas.Threshold(
            name=name, value=value, status=_threshold_status(value, low, high, len(p.missing))
        )
        for name, value in sorted(p.thresholds.items(), key=lambda kv: kv[1])
    ]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/teams", response_model=list[schemas.Team])
def teams(session: SessionDep, season: int | None = None) -> list[schemas.Team]:
    season_id = season or default_current_season()
    out = []
    for abbr, name in _season_teams(session, season_id):
        try:
            p = team_payroll(session, abbr, season_id)
        except LookupError:
            out.append(schemas.Team(abbreviation=abbr, name=name, payroll_estimate=None,
                                    payroll_low=None, payroll_high=None, roster_size=0,
                                    missing_salaries=0, thresholds=[]))  # fmt: skip
            continue
        out.append(
            schemas.Team(
                abbreviation=abbr,
                name=name,
                payroll_estimate=p.total(),
                payroll_low=p.total("low"),
                payroll_high=p.total("high"),
                roster_size=len(p.lines),
                missing_salaries=len(p.missing),
                thresholds=_thresholds(p),
            )
        )
    return out


@app.get("/teams/{abbreviation}/payroll", response_model=schemas.Payroll)
def payroll(abbreviation: str, session: SessionDep, season: int | None = None) -> schemas.Payroll:
    season_id = season or default_current_season()
    current = {a for a, _ in _season_teams(session, season_id)}
    if abbreviation.upper() not in current:
        raise HTTPException(404, f"unknown team {abbreviation!r}")
    try:
        p = team_payroll(session, abbreviation, season_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    est, low, high = p.total(), p.total("low"), p.total("high")
    lines = [
        schemas.PayrollLine(
            player_id=line.player_id, player=line.player, roster_status=line.roster_status,
            kind=_kind(line.method, line.estimate), method=line.method, estimate=line.estimate,
            low=line.low, high=line.high,
            basis=line.basis or ("no ledger entry" if line.contract_key is None
                                 else "no defensible estimate" if line.estimate is None
                                 else None),
            source_url=line.source_url,
        )
        for line in p.lines
    ]  # fmt: skip
    thresholds = _thresholds(p)
    excludes = list(EXCLUDES)
    if not p.dead_money_lines:
        excludes.insert(0, "dead money (none recorded)")
    if not p.cap_hold_lines:
        excludes.insert(1, "cap holds (none recorded)")
    return schemas.Payroll(
        team=p.team,
        abbreviation=abbreviation.upper(),
        season_id=season_id,
        season_label=season_label(season_id),
        roster_as_of=p.as_of,
        lines=lines,
        total_estimate=est,
        total_low=low,
        total_high=high,
        observed_total=p.observed_total,
        assumed_total=est - p.observed_total - p.dead_money_total,
        dead_money_total=p.dead_money_total,
        missing=len(p.missing),
        thresholds=thresholds,
        excludes=excludes,
    )


@app.get("/players/search", response_model=list[schemas.PlayerHit])
def search_players(
    session: SessionDep, q: Annotated[str, Query(min_length=2, max_length=60)]
) -> list[schemas.PlayerHit]:
    rows = session.execute(
        text(
            """
            SELECT p.player_id, p.full_name, p.from_year, p.to_year, cur.abbreviation
            FROM ref.players p
            LEFT JOIN LATERAL (
                SELECT t.abbreviation FROM assets.roster_snapshots r
                JOIN ref.teams t ON t.franchise_id = r.franchise_id
                     AND t.valid_during @> r.as_of
                WHERE r.player_id = p.player_id
                  AND r.as_of = (SELECT max(as_of) FROM assets.roster_snapshots)
                LIMIT 1
            ) cur ON true
            WHERE p.full_name ILIKE '%' || :q || '%'
               OR p.name_normalized LIKE '%' || lower(:q) || '%'
            ORDER BY (cur.abbreviation IS NULL), p.to_year DESC NULLS LAST, p.full_name
            LIMIT 20
            """
        ),
        {"q": q},
    ).all()
    return [
        schemas.PlayerHit(player_id=r[0], name=r[1], from_year=r[2], to_year=r[3], team=r[4])
        for r in rows
    ]


def _one(session: Session, sql: str, **params: Any) -> dict[str, Any] | None:
    row = session.execute(text(sql), params).mappings().first()
    return dict(row) if row else None


@app.get("/players/{player_id}", response_model=schemas.Player)
def player(player_id: int, session: SessionDep) -> schemas.Player:
    bio = _one(
        session,
        """
        SELECT player_id, full_name AS name, birth_date::text AS birth_date,
               height_in::float AS height_in, weight_lb, draft_year, draft_round,
               draft_number, from_year, to_year
        FROM ref.players WHERE player_id = :p
        """,
        p=player_id,
    )
    if bio is None:
        raise HTTPException(404, f"no player {player_id}")
    roster = _one(
        session,
        """
        SELECT t.abbreviation AS team, r.roster_status FROM assets.roster_snapshots r
        JOIN ref.teams t ON t.franchise_id = r.franchise_id AND t.valid_during @> r.as_of
        WHERE r.player_id = :p AND r.as_of = (SELECT max(as_of) FROM assets.roster_snapshots)
        """,
        p=player_id,
    ) or {"team": None, "roster_status": None}
    seasons = [
        schemas.SeasonLine(season_label=season_label(r["season_id"]), **r)
        for r in session.execute(
            text(
                """
                WITH split AS (
                    SELECT s.season_id, s.season_type,
                           string_agg(t.abbreviation, ', ' ORDER BY t.abbreviation) AS teams,
                           count(*) AS n
                    FROM stats.player_season_stats s
                    JOIN ref.teams t ON t.franchise_id = s.franchise_id
                         AND s.season_id BETWEEN t.first_season_id AND t.last_season_id
                    WHERE s.player_id = :p AND s.franchise_id IS NOT NULL
                    GROUP BY 1, 2
                )
                SELECT s.season_id, s.season_type,
                       CASE WHEN sp.n > 1 THEN 'TOT (' || sp.teams || ')'
                            ELSE COALESCE(sp.teams, '') END AS teams,
                       s.gp, s.min::float AS min, s.pts, s.reb, s.ast, s.stl, s.blk, s.tov,
                       s.fgm, s.fga, s.fg3m, s.fg3a, s.ftm, s.fta,
                       a.ts_pct::float AS ts_pct, a.usg_pct::float AS usg_pct,
                       a.net_rating::float AS net_rating
                FROM stats.player_season_stats s
                LEFT JOIN split sp USING (season_id, season_type)
                LEFT JOIN stats.player_advanced_metrics a
                       ON a.player_id = s.player_id AND a.season_id = s.season_id
                      AND a.season_type = s.season_type
                WHERE s.player_id = :p AND s.franchise_id IS NULL
                ORDER BY s.season_id DESC,
                         array_position(ARRAY['regular', 'playin', 'playoffs'], s.season_type)
                """
            ),
            {"p": player_id},
        ).mappings()
    ]
    pt_season = session.execute(
        text(
            "SELECT max(season_id) FROM stats.player_play_types "
            "WHERE player_id = :p AND season_type = 'regular'"
        ),
        {"p": player_id},
    ).scalar_one()
    play_types = [
        schemas.PlayType(**r)
        for r in session.execute(
            text(
                """
                SELECT p.play_type, p.type_grouping,
                       COALESCE((SELECT t.abbreviation FROM ref.teams t
                                 WHERE t.franchise_id = p.franchise_id
                                 ORDER BY upper(t.valid_during) DESC LIMIT 1), '') AS team,
                       p.poss, p.poss_pct::float AS poss_pct, p.ppp::float AS ppp,
                       p.percentile::float AS percentile, p.quality_flag
                FROM stats.player_play_types p
                WHERE p.player_id = :p AND p.season_id = :s AND p.season_type = 'regular'
                ORDER BY p.type_grouping DESC, p.poss DESC NULLS LAST
                """
            ),
            {"p": player_id, "s": pt_season},
        ).mappings()
    ] if pt_season is not None else []  # fmt: skip
    mu_season = session.execute(
        text(
            "SELECT max(season_id) FROM stats.defensive_matchups WHERE season_type = 'regular' "
            "AND (off_player_id = :p OR def_player_id = :p)"
        ),
        {"p": player_id},
    ).scalar_one()

    def matchups(side: str, other: str) -> list[schemas.Matchup]:
        if mu_season is None:
            return []
        rows = session.execute(
            text(
                f"""
                SELECT m.{other} AS opponent_id, o.full_name AS opponent, m.gp,
                       m.partial_poss::float AS partial_poss,
                       m.matchup_sec::float AS matchup_sec, m.player_pts,
                       m.matchup_fgm AS fgm, m.matchup_fga AS fga, m.quality_flag
                FROM stats.defensive_matchups m JOIN ref.players o ON o.player_id = m.{other}
                WHERE m.{side} = :p AND m.season_id = :s AND m.season_type = 'regular'
                ORDER BY m.partial_poss DESC NULLS LAST LIMIT 8
                """  # side/other are constants, not user input
            ),
            {"p": player_id, "s": mu_season},
        ).mappings()
        return [schemas.Matchup(**r) for r in rows]

    arche_season, archetypes = _archetypes(session, player_id)
    sim_season, similar = _similar(session, player_id)
    return schemas.Player(
        **bio,
        archetype_season=arche_season,
        archetypes=archetypes,
        similar_season=sim_season,
        similar=similar,
        ratings=_ratings(session, player_id),
        team=roster["team"],
        roster_status=roster["roster_status"],
        seasons=seasons,
        play_types_season=pt_season,
        play_types=play_types,
        matchups_season=mu_season,
        guarded_by=matchups("off_player_id", "def_player_id"),
        guarding=matchups("def_player_id", "off_player_id"),
    )


def _archetypes(
    session: Session, player_id: int
) -> tuple[int | None, list[schemas.ArchetypeShare]]:
    """Memberships in the latest qualified season, from the production archetype model."""
    rows = session.execute(
        text(
            """
            WITH m AS (SELECT model_id FROM ml.models
                       WHERE name = 'archetypes' AND status = 'production'
                       ORDER BY model_id DESC LIMIT 1),
                 s AS (SELECT max(season_id) AS season_id FROM ml.player_archetypes
                       WHERE player_id = :p AND model_id = (SELECT model_id FROM m))
            SELECT a.season_id, a.archetype_id, d.label, d.label_status,
                   a.membership_prob::float AS membership
            FROM ml.player_archetypes a
            JOIN ml.archetype_definitions d USING (model_id, archetype_id)
            WHERE a.model_id = (SELECT model_id FROM m) AND a.player_id = :p
              AND a.season_id = (SELECT season_id FROM s)
            ORDER BY a.membership_prob DESC
            """
        ),
        {"p": player_id},
    ).mappings()
    out = [dict(r) for r in rows]
    if not out:
        return None, []
    season = int(out[0]["season_id"])
    return season, [
        schemas.ArchetypeShare(**{k: v for k, v in r.items() if k != "season_id"}) for r in out
    ]


def _similar(session: Session, player_id: int) -> tuple[int | None, list[schemas.Comparable]]:
    """Five nearest player-seasons for the latest qualified season (latest similarity model)."""
    rows = session.execute(
        text(
            """
            WITH m AS (SELECT model_id FROM ml.models WHERE name = 'similarity'
                       ORDER BY model_id DESC LIMIT 1),
                 s AS (SELECT max(season_id) AS season_id FROM ml.player_similarity
                       WHERE player_id = :p AND model_id = (SELECT model_id FROM m))
            SELECT x.season_id AS query_season, x.neighbor_player_id AS player_id,
                   n.full_name AS name, x.neighbor_season_id AS season_id, x.rank,
                   x.distance::float AS distance, x.explanation
            FROM ml.player_similarity x JOIN ref.players n ON n.player_id = x.neighbor_player_id
            WHERE x.model_id = (SELECT model_id FROM m) AND x.player_id = :p
              AND x.season_id = (SELECT season_id FROM s) AND x.rank <= 5
            ORDER BY x.rank
            """
        ),
        {"p": player_id},
    ).mappings()
    out = [dict(r) for r in rows]
    if not out:
        return None, []
    season = int(out[0]["query_season"])
    return season, [
        schemas.Comparable(
            player_id=r["player_id"], name=r["name"], season_id=r["season_id"],
            season_label=season_label(r["season_id"]), rank=r["rank"], distance=r["distance"],
            most_alike=r["explanation"]["most_alike"],
            most_different=r["explanation"]["most_different"],
        )
        for r in out
    ]  # fmt: skip


def _ratings(session: Session, player_id: int) -> list[schemas.Rating]:
    rows = session.execute(
        text(
            """
            SELECT r.season_id, r.o::float AS o, r.d::float AS d, r.net::float AS net,
                   r.se_o::float AS se_o, r.se_d::float AS se_d,
                   r.possessions::float AS possessions
            FROM ml.player_ratings r
            WHERE r.player_id = :p AND r.model_id = (
                SELECT model_id FROM ml.models WHERE name = 'rapm' AND status = 'production'
                ORDER BY model_id DESC LIMIT 1)
            ORDER BY r.season_id DESC
            """
        ),
        {"p": player_id},
    ).mappings()
    return [schemas.Rating(season_label=season_label(r["season_id"]), **r) for r in rows]
