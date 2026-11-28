"""SWISH API (read-only). Serves only what is in the database; nothing is computed from
memory or filled in. Run locally:

    uv run uvicorn swish.api.app:app --reload --port 8000
"""

from __future__ import annotations

import os
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Iterator
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.responses import Response as StarletteResponse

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

# The hosted API sits far from its database, so every query pays a network round trip. The
# data only changes when it is reloaded, so successful GET responses are kept in memory for a
# while (bounded; oldest dropped first). Off unless SWISH_API_CACHE_SECONDS is set, so local
# work and tests always see fresh data.
CACHE_SECONDS = int(os.environ.get("SWISH_API_CACHE_SECONDS", "0"))
CACHE_ENTRIES = 400
_cache: OrderedDict[str, tuple[float, bytes, str]] = OrderedDict()


@app.middleware("http")
async def cache_get_responses(
    request: Request, call_next: Callable[[Request], Awaitable[StarletteResponse]]
) -> StarletteResponse:
    if not CACHE_SECONDS or request.method != "GET" or request.url.path == "/health":
        return await call_next(request)
    key = str(request.url.include_query_params())
    hit = _cache.get(key)
    if hit is not None and time.monotonic() - hit[0] < CACHE_SECONDS:
        _cache.move_to_end(key)
        return Response(content=hit[1], media_type=hit[2])
    response = await call_next(request)
    if response.status_code != 200:
        return response
    body = b"".join([chunk async for chunk in response.body_iterator])  # type: ignore[attr-defined]
    media_type = response.headers.get("content-type", "application/json")
    _cache[key] = (time.monotonic(), body, media_type)
    _cache.move_to_end(key)
    while len(_cache) > CACHE_ENTRIES:
        _cache.popitem(last=False)
    return Response(content=body, media_type=media_type)


EXCLUDES = [
    "incentive bonuses (not modelled)",
    "exception use so far this season (not tracked; availability is shown separately)",
]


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
        dead_money=[
            schemas.DeadMoney(
                player=d.player, kind=d.kind, amount=d.amount, source_url=d.source_url
            )
            for d in p.dead_money_lines
        ],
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
        **_profile(session, player_id),
        undervaluation=_undervaluation(session, player_id),
        contract=_contract_value(session, player_id),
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


def _profile(session: Session, player_id: int) -> dict[str, Any]:
    row = session.execute(
        text(
            """
            SELECT season_id, z FROM features.player_season_features
            WHERE player_id = :p AND qualified AND tier = 'full'
            ORDER BY season_id DESC LIMIT 1
            """
        ),
        {"p": player_id},
    ).first()
    if row is None:
        return {"profile_season": None, "profile": {}}
    return {"profile_season": int(row.season_id), "profile": dict(row.z)}


_MAP_CACHE: dict[str, Any] = {}


@app.get("/archetypes/map", response_model=schemas.ArchetypeMap)
def archetype_map(session: SessionDep, season: int | None = None) -> schemas.ArchetypeMap:
    """2-D PCA of the archetype feature space (fitted on the model's training seasons; for
    display only, clusters were fitted in the full space) with each player's main archetype."""
    import numpy as np
    import pandas as pd
    from sklearn.decomposition import PCA

    from swish.features.player_season import CLUSTER_FEATURES
    from swish.models.archetypes.fit import group_weights

    model = session.execute(
        text(
            "SELECT model_id, trained_through_season FROM ml.models WHERE name = 'archetypes' "
            "AND status = 'production' ORDER BY model_id DESC LIMIT 1"
        )
    ).first()
    if model is None:
        raise HTTPException(404, "no production archetype model")
    key = f"pca-{model.model_id}"
    rows = session.execute(
        text(
            """
            SELECT f.player_id, f.season_id, f.z, p.full_name,
                   a.archetype_id, a.membership_prob::float AS prob
            FROM features.player_season_features f
            JOIN ref.players p USING (player_id)
            JOIN LATERAL (
                SELECT archetype_id, membership_prob FROM ml.player_archetypes x
                WHERE x.model_id = :m AND x.player_id = f.player_id AND x.season_id = f.season_id
                ORDER BY membership_prob DESC LIMIT 1
            ) a ON true
            WHERE f.qualified AND f.tier = 'full'
            """
        ),
        {"m": model.model_id},
    ).all()
    seasons = sorted({int(r.season_id) for r in rows})
    if not seasons:
        raise HTTPException(404, "no archetype assignments")
    counts = {s_: sum(1 for r in rows if r.season_id == s_) for s_ in seasons}
    full = [s_ for s_ in seasons if counts[s_] >= 200]  # skip a season still in its first weeks
    season_id = season if season in seasons else (full or seasons)[-1]
    w = group_weights(CLUSTER_FEATURES)
    if key not in _MAP_CACHE:
        train = np.array(
            [[r.z[f] for f in CLUSTER_FEATURES] for r in rows
             if r.season_id <= model.trained_through_season]
        ) * w  # fmt: skip
        _MAP_CACHE[key] = PCA(n_components=2, random_state=0).fit(train)
    pca = _MAP_CACHE[key]
    sel = [r for r in rows if r.season_id == season_id]
    xy = pca.transform(np.array([[r.z[f] for f in CLUSTER_FEATURES] for r in sel]) * w)
    defs = session.execute(
        text(
            "SELECT archetype_id, label, label_status, size, centroid "
            "FROM ml.archetype_definitions WHERE model_id = :m ORDER BY archetype_id"
        ),
        {"m": model.model_id},
    ).all()
    infos = []
    for d in defs:
        top = pd.Series(d.centroid).sort_values(key=abs, ascending=False).head(3)
        infos.append(
            schemas.ArchetypeInfo(
                archetype_id=d.archetype_id, label=d.label, label_status=d.label_status,
                size=d.size,
                top_features=[{"feature": str(k), "z": round(float(v), 2)} for k, v in top.items()],
            )
        )  # fmt: skip
    return schemas.ArchetypeMap(
        season_id=season_id,
        season_label=season_label(season_id),
        seasons=seasons,
        projection=f"PCA (2 components, {pca.explained_variance_ratio_.sum():.0%} of variance)",
        archetypes=infos,
        points=[
            schemas.MapPoint(
                player_id=r.player_id,
                name=r.full_name,
                x=round(float(p[0]), 3),
                y=round(float(p[1]), 3),
                archetype_id=r.archetype_id,
                membership=r.prob,
            )
            for r, p in zip(sel, xy, strict=True)
        ],
    )


def _undervaluation(session: Session, player_id: int) -> list[schemas.Undervaluation]:
    rows = session.execute(
        text(
            """
            SELECT season_id, value::float AS value, conventional::float AS conventional,
                   undervaluation::float AS undervaluation, percentile::float AS percentile,
                   drivers
            FROM ml.player_undervaluation
            WHERE player_id = :p AND model_id = (
                SELECT model_id FROM ml.models WHERE name = 'undervaluation'
                AND status = 'production' ORDER BY model_id DESC LIMIT 1)
            ORDER BY season_id DESC
            """
        ),
        {"p": player_id},
    ).mappings()
    return [schemas.Undervaluation(season_label=season_label(r["season_id"]), **r) for r in rows]


@app.post("/trades/evaluate", response_model=schemas.TradeEvaluation)
def evaluate_trade(req: schemas.TradeRequest, session: SessionDep) -> schemas.TradeEvaluation:
    """Two-team trade: CBA salary-matching legality, kept separate from each side's value change."""
    from swish.trade.evaluate import PickRef, Side, evaluate

    if len(req.sides) != 2 or req.sides[0].team.upper() == req.sides[1].team.upper():
        raise HTTPException(422, "a trade needs exactly two different teams")
    season_id = req.season or default_current_season()
    current = {a for a, _ in _season_teams(session, season_id)}
    sides = []
    for s in req.sides:
        if s.team.upper() not in current:
            raise HTTPException(404, f"unknown team {s.team!r}")
        sides.append(
            Side(
                s.team.upper(), list(s.players),
                [PickRef(p.original.upper(), p.year, p.round) for p in s.picks], s.cash,
                max(0, s.stored_tpe),
            )
        )  # fmt: skip
    try:
        res = evaluate(session, sides[0], sides[1], season_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    return schemas.TradeEvaluation.model_validate(res)


@app.get("/sim/season", response_model=schemas.SeasonSim)
def season_sim(session: SessionDep, season: int | None = None) -> schemas.SeasonSim:
    """The latest stored season simulation: wins, playoff and title odds, 2027 pick odds."""
    season_id = season or default_current_season()
    run = _one(
        session,
        "SELECT run_id, as_of, iterations, notes FROM sim.season_runs WHERE season_id = :s"
        " ORDER BY run_id DESC LIMIT 1",
        s=season_id,
    )
    if run is None:
        raise HTTPException(404, f"no simulation stored for season {season_id}")
    rows = session.execute(
        text(
            "SELECT t.abbreviation, f.canonical_name, ts.conference, o.* FROM sim.team_outcomes o"
            " JOIN ref.franchises f USING (franchise_id)"
            " JOIN ref.team_seasons ts ON ts.franchise_id = o.franchise_id AND ts.season_id = :s"
            " JOIN ref.teams t ON t.franchise_id = o.franchise_id"
            " AND (upper_inf(t.valid_during) OR upper(t.valid_during) > current_date)"
            " WHERE o.run_id = :r ORDER BY o.wins_mean DESC"
        ),
        {"s": season_id, "r": run["run_id"]},
    ).mappings()
    teams = [
        schemas.SimTeam(
            abbreviation=r["abbreviation"], name=r["canonical_name"], conference=r["conference"],
            strength_mean=float(r["strength_mean"]), strength_sd=float(r["strength_sd"]),
            wins_mean=float(r["wins_mean"]), wins_p10=float(r["wins_p10"]),
            wins_p90=float(r["wins_p90"]), p_playoffs=float(r["p_playoffs"]),
            p_finals=float(r["p_finals"]), p_title=float(r["p_title"]),
            pick_dist=[float(x) for x in r["pick_dist"]],
            pick_expected_slot=float(r["pick_value"]["expected_slot"]),
            pick_par4=float(r["pick_value"]["expected_par4"]),
        )
        for r in rows
    ]  # fmt: skip
    return schemas.SeasonSim(
        run_id=run["run_id"], season_id=season_id, season_label=season_label(season_id),
        as_of=str(run["as_of"])[:16], iterations=run["iterations"], notes=list(run["notes"]),
        teams=teams,
    )  # fmt: skip


@app.get("/trades/search", response_model=schemas.TradeSearch)
def search_trades(
    session: SessionDep,
    us: str,
    them: str,
    max_players: int = 3,
    tolerance_m: float = 0.0,
    solutions: int = 5,
    season: int | None = None,
) -> schemas.TradeSearch:
    """CP-SAT search for salary-legal packages that raise our surplus. Every package returned is
    re-checked by the rules engine."""
    from swish.trade.evaluate import search_trades as run_search

    season_id = season or default_current_season()
    current = {a for a, _ in _season_teams(session, season_id)}
    if us.upper() not in current or them.upper() not in current or us.upper() == them.upper():
        raise HTTPException(422, "two different, current teams are required")
    res = run_search(
        session, us.upper(), them.upper(), season_id, max(1, min(max_players, 4)),
        int(tolerance_m * 1e6), max(1, min(solutions, 10)),
    )  # fmt: skip
    return schemas.TradeSearch.model_validate(res)


# 10,000 runs of all 30 teams peak near 450 MB; the hosted API (512 MB) lowers this cap.
FRANCHISE_MAX_ITERS = int(os.environ.get("SWISH_FRANCHISE_MAX_ITERS", "20000"))
_franchise_runs: dict[tuple[int, int, int, float], dict[str, Any]] = {}


@app.get("/sim/franchise", response_model=schemas.FranchiseSim)
def franchise_sim(
    session: SessionDep,
    team: str,
    seasons: int = 10,
    iters: int = 10_000,
    resign_p: float = 0.6,
) -> schemas.FranchiseSim:
    """Multi-season outlook for one team. Policies (re-sign probability, replacement-level
    signings, no trades) are labelled assumptions; horizons beyond 3 are speculative."""
    from swish.models.franchise import multiseason as ms
    from swish.models.valuation import basis as b

    season_id = default_current_season()
    abbr = team.upper()
    if abbr not in {a for a, _ in _season_teams(session, season_id)}:
        raise HTTPException(404, f"unknown team {team!r}")
    params = (
        season_id,
        max(1, min(seasons, 10)),
        max(500, min(iters, FRANCHISE_MAX_ITERS)),
        min(max(resign_p, 0.0), 1.0),
    )
    # one run simulates all 30 teams, so every team page reuses it
    res = _franchise_runs.get(params)
    if res is None:
        rapm_id = int(session.execute(text(
            "SELECT model_id FROM ml.models WHERE name = 'rapm' AND status = 'production'"
            " ORDER BY model_id DESC LIMIT 1")).scalar_one())  # fmt: skip
        rep = b.replacement_level(session, rapm_id, season_id)
        roster = ms.build(session, rapm_id, rep.net, season_id)
        res = ms.simulate(roster, *params[1:])
        if CACHE_SECONDS:
            _franchise_runs.clear()
            _franchise_runs[params] = res
    rows = [schemas.FranchiseSeason(**r) for r in res["rows"] if r["abbr"] == abbr]
    return schemas.FranchiseSim(
        team=abbr, iterations=res["iterations"], seasons=res["seasons"],
        resign_p=res["resign_p"], notes=res["notes"], rows=rows,
    )  # fmt: skip


@app.post("/gm/ask", response_model=schemas.GmAnswer)
def gm_ask(req: schemas.GmQuestion, session: SessionDep) -> schemas.GmAnswer:
    """AI GM: answers only through SWISH tools; every number and player name is checked against
    the tool results before the answer is returned."""
    from swish.gm import agent

    q = req.question.strip()
    if not 3 <= len(q) <= 500:
        raise HTTPException(422, "question must be 3-500 characters")
    try:
        client, model = agent.gemini_from_settings()
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    try:
        a = agent.ask(session, q, client, model_name=model)
    except RuntimeError as exc:  # every configured model overloaded
        raise HTTPException(503, f"{exc}. Try again in a minute.") from exc
    return schemas.GmAnswer(
        question=a.question, answer=a.answer, grounded=a.grounded, repaired=a.repaired,
        removed_sentences=a.removed_sentences,
        ungrounded=a.report.ungrounded_numbers + a.report.ungrounded_names,
        tool_calls=[schemas.GmToolCall(**t) for t in a.trace], model=a.model, seconds=a.seconds,
    )  # fmt: skip


@app.get("/teams/{abbreviation}/picks", response_model=schemas.TeamPicks)
def team_picks(abbreviation: str, session: SessionDep) -> schemas.TeamPicks:
    """A team's 2027-2033 picks, derived from the cited pick ledger (NBA.com trackers since
    July 2021). Swaps, conditional ("least favorable of ...") and unspecified picks are listed
    separately because they don't resolve to one pick."""
    from swish.trade import picks as pk

    t = abbreviation.upper()
    teams = pk.current_teams(session)
    if t not in teams:
        raise HTTPException(404, f"unknown team {abbreviation!r}")
    r = pk.derive(pk.load_moves(session), teams)

    def held(o: pk.Ownership) -> schemas.PickHeld:
        return schemas.PickHeld(**o.__dict__)

    def mv(m: pk.Move) -> schemas.PickMove:
        return schemas.PickMove(
            movement_id=m.movement_id, date=str(m.day) if m.day else None, to=m.to,
            sender=m.frm, original=m.original, description=m.description,
        )  # fmt: skip

    return schemas.TeamPicks(
        team=t,
        coverage="trades listed on NBA.com trade trackers since July 2021; 'own_no_trade' means "
        "no recorded trade in that window",
        holds=[held(o) for o in r["ownership"] if o.holder == t],
        owed=[held(o) for o in r["ownership"] if o.original == t and o.holder != t],
        swaps_received=[mv(m) for m in r["swaps"] if m.to == t],
        swaps_given=[mv(m) for m in r["swaps"] if m.frm == t],
        conditional_received=[mv(m) for m in r["composite"] if m.to == t],
        conditional_given=[mv(m) for m in r["composite"] if m.frm == t],
        unresolved_received=[mv(m) for m in r["unresolved"] if m.to == t],
    )


@app.get("/teams/{abbreviation}/targets", response_model=schemas.TradeTargets)
def trade_targets(abbreviation: str, session: SessionDep, limit: int = 15) -> schemas.TradeTargets:
    """Discovery: archetype gaps vs the simulation's strongest teams, and players elsewhere who
    fill them with positive contract surplus. Leads for the trade desk, not recommendations."""
    from swish.trade.discovery import targets

    season_id = default_current_season()
    t = abbreviation.upper()
    if t not in {a for a, _ in _season_teams(session, season_id)}:
        raise HTTPException(404, f"unknown team {abbreviation!r}")
    try:
        r = targets(session, t, season_id, max(1, min(limit, 30)))
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    return schemas.TradeTargets.model_validate(r)


@app.get("/teams/{abbreviation}/exceptions", response_model=schemas.TeamExceptions)
def team_exception_status(abbreviation: str, session: SessionDep) -> schemas.TeamExceptions:
    """Which mid-level and bi-annual exceptions the team can use, from its payroll range and
    the cited CBA rules. Prior use this season isn't tracked."""
    import yaml

    from swish.finance.exceptions import RULES_PATH, team_exceptions

    season_id = default_current_season()
    t = abbreviation.upper()
    if t not in {a for a, _ in _season_teams(session, season_id)}:
        raise HTTPException(404, f"unknown team {abbreviation!r}")
    p = team_payroll(session, t, season_id)
    amounts = {
        str(k): int(v)
        for k, v in session.execute(
            text("SELECT parameter, value_usd FROM finance.cba_parameters WHERE season_id = :s"),
            {"s": season_id},
        ).all()
    }
    rules = yaml.safe_load(RULES_PATH.read_text())
    ex = team_exceptions(p.total(), p.total("low"), p.total("high"), amounts, p.thresholds, rules)
    return schemas.TeamExceptions(
        team=t, season_label=season_label(season_id), payroll_estimate=p.total(),
        payroll_low=p.total("low"), payroll_high=p.total("high"),
        exceptions=[schemas.CapException(**e.__dict__) for e in ex],
        not_tracked=list(rules["not_tracked"]),
    )  # fmt: skip


@app.post("/trades/impact", response_model=schemas.TradeImpact)
def trade_impact(req: schemas.TradeRequest, session: SessionDep) -> schemas.TradeImpact:
    """This season's simulated wins, playoff and title odds before and after the trade's
    players move (picks and cash don't change this season). About 4 seconds."""
    from swish.trade.evaluate import Side, season_impact

    if len(req.sides) != 2 or req.sides[0].team.upper() == req.sides[1].team.upper():
        raise HTTPException(422, "a trade needs exactly two different teams")
    season_id = req.season or default_current_season()
    current = {a for a, _ in _season_teams(session, season_id)}
    sides = []
    for s in req.sides:
        if s.team.upper() not in current:
            raise HTTPException(404, f"unknown team {s.team!r}")
        sides.append(Side(s.team.upper(), list(s.players)))
    return schemas.TradeImpact.model_validate(season_impact(session, sides[0], sides[1], season_id))


def _contract_value(session: Session, player_id: int) -> schemas.ContractValue | None:
    season_id = default_current_season()
    r = _one(
        session,
        "SELECT salary_usd, market_value_usd, surplus_usd, surplus_low_usd, surplus_high_usd,"
        " par::float AS par FROM ml.contract_surplus WHERE player_id = :p AND season_id = :s"
        " AND model_id = (SELECT max(model_id) FROM ml.models WHERE name = 'contract_surplus')"
        " ORDER BY contract_id LIMIT 1",
        p=player_id,
        s=season_id,
    )
    if r is None:
        return None
    return schemas.ContractValue(
        season_label=season_label(season_id), salary=r["salary_usd"],
        market_value=r["market_value_usd"], surplus=r["surplus_usd"],
        surplus_low=r["surplus_low_usd"], surplus_high=r["surplus_high_usd"], par=r["par"],
    )  # fmt: skip
