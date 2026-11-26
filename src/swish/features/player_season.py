"""Player-season feature set v1 (docs/05-ml-research-plan.md §5.0-5.1).

- **Rates, not totals:** counting stats per 100 of the player's own possessions (NBA Stats'
  ``poss``); shot diet and creation as shares of the player's FGA or minutes.
- **Era adjustment:** z-scores within each season against qualified players (>= 500 minutes), so
  2026's three-point environment is not compared raw with 2012's.
- **Small samples:** shooting percentages are shrunk toward the season's league rate with a
  beta-binomial (empirical-Bayes) prior whose strength is fitted **only on training seasons**.
- **Two tiers:** ``box`` for every season, ``full`` adds tracking from 2013-14. A feature that
  does not exist for a season is absent, never zero (NBA Stats returns 0 before coverage).
- **Context features** (age, height, weight) are stored for display and never used to cluster.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

VERSION = "player_season_v1"
QUALIFIED_MINUTES = 500
TRACKING_FIRST_SEASON = 2013


@dataclass(frozen=True)
class FeatureDef:
    name: str
    group: str
    tier: str  # "box" (all seasons) or "full" (tracking seasons only)
    cluster: bool  # used for archetypes / similarity
    definition: str


FEATURES: tuple[FeatureDef, ...] = (
    FeatureDef("pts_100", "scoring", "box", True, "points per 100 possessions"),
    FeatureDef("ts_pct", "scoring", "box", True, "true shooting %, EB-shrunk to season rate"),
    FeatureDef("fta_rate", "scoring", "box", True, "FTA / FGA"),
    FeatureDef("fg3a_rate", "scoring", "box", True, "3PA / FGA"),
    FeatureDef("usg_pct", "scoring", "box", True, "usage % (NBA Stats)"),
    FeatureDef("rim_share", "shot_diet", "box", True, "share of zone FGA in the restricted area"),
    FeatureDef("paint_share", "shot_diet", "box", True, "share of zone FGA in the paint (non-RA)"),
    FeatureDef("mid_share", "shot_diet", "box", True, "share of zone FGA from mid-range"),
    FeatureDef("corner3_share", "shot_diet", "box", True, "share of zone FGA from the corners"),
    FeatureDef("ab3_share", "shot_diet", "box", True, "share of zone FGA above the break"),
    FeatureDef("ast_pct", "creation", "box", True, "assist % (NBA Stats)"),
    FeatureDef("potential_ast_100", "creation", "full", True, "potential assists per 100 poss"),
    FeatureDef("drives_100", "creation", "full", True, "drives per 100 possessions"),
    FeatureDef("ball_share", "creation", "full", True, "time of possession / minutes played"),
    FeatureDef("pullup_share", "creation", "full", True, "pull-up FGA / FGA"),
    FeatureDef("catch_shoot_share", "creation", "full", True, "catch-and-shoot FGA / FGA"),
    FeatureDef("tov_pct", "ball_security", "box", True, "TOV / (FGA + 0.44 FTA + TOV)"),
    FeatureDef("ast_tov", "ball_security", "box", True, "AST / TOV"),
    FeatureDef("oreb_pct", "rebounding", "box", True, "offensive rebound % (NBA Stats)"),
    FeatureDef("dreb_pct", "rebounding", "box", True, "defensive rebound % (NBA Stats)"),
    FeatureDef("stl_100", "defence", "box", True, "steals per 100 possessions"),
    FeatureDef("blk_100", "defence", "box", True, "blocks per 100 possessions"),
    FeatureDef("pf_100", "defence", "box", True, "personal fouls per 100 possessions"),
    FeatureDef("rim_dfga_100", "defence", "full", True, "rim shots defended per 100 poss"),
    FeatureDef("rim_dfg_pct", "defence", "full", True, "opponent rim FG% defended, EB-shrunk"),
    FeatureDef("age", "context", "box", False, "NBA Stats age for the season"),
    FeatureDef("height_in", "context", "box", False, "listed height, inches"),
    FeatureDef("weight_lb", "context", "box", False, "listed weight, pounds"),
)
BY_NAME = {f.name: f for f in FEATURES}
CLUSTER_FEATURES = tuple(f.name for f in FEATURES if f.cluster)
BOX_CLUSTER_FEATURES = tuple(f.name for f in FEATURES if f.cluster and f.tier == "box")

INPUT_SQL = """
SELECT s.player_id, s.season_id, s.min::float AS min, s.gp, s.age::float AS age,
       s.pts, s.fga, s.fta, s.fg3a, s.ast, s.tov, s.stl, s.blk, s.pf,
       a.poss::float AS poss, a.usg_pct::float AS usg_pct, a.ast_pct::float AS ast_pct,
       a.oreb_pct::float AS oreb_pct, a.dreb_pct::float AS dreb_pct,
       z.restricted_area__fga::float AS z_rim, z.in_the_paint_non_ra__fga::float AS z_paint,
       z.mid_range__fga::float AS z_mid, z.corner_3__fga::float AS z_corner3,
       z.above_the_break_3__fga::float AS z_ab3,
       pa.potential_ast::float AS potential_ast, d.drives::float AS drives,
       po.time_of_poss::float AS time_of_poss, pu.pull_up_fga::float AS pull_up_fga,
       cs.catch_shoot_fga::float AS catch_shoot_fga,
       rd.def_rim_fgm::float AS def_rim_fgm, rd.def_rim_fga::float AS def_rim_fga,
       p.height_in::float AS height_in, p.weight_lb::float AS weight_lb,
       (SELECT max(g.game_date) FROM stats.games g
        WHERE g.season_id = s.season_id AND g.season_type = 'regular') AS as_of_date
FROM stats.player_season_stats s
JOIN ref.players p USING (player_id)
LEFT JOIN stats.player_advanced_metrics a USING (player_id, season_id, season_type)
LEFT JOIN stats.player_shot_zones z USING (player_id, season_id, season_type)
LEFT JOIN stats.player_tracking_passing pa USING (player_id, season_id, season_type)
LEFT JOIN stats.player_tracking_drives d USING (player_id, season_id, season_type)
LEFT JOIN stats.player_tracking_possessions po USING (player_id, season_id, season_type)
LEFT JOIN stats.player_tracking_pull_up pu USING (player_id, season_id, season_type)
LEFT JOIN stats.player_tracking_catch_shoot cs USING (player_id, season_id, season_type)
LEFT JOIN stats.player_tracking_rim_defense rd USING (player_id, season_id, season_type)
WHERE s.franchise_id IS NULL AND s.season_type = 'regular' AND s.min > 0
  AND s.season_id BETWEEN :first AND :last
"""


def load_inputs(session: Session, first: int, last: int) -> pd.DataFrame:
    rows = session.execute(text(INPUT_SQL), {"first": first, "last": last}).mappings().all()
    return pd.DataFrame([dict(r) for r in rows])


def _div(num: pd.Series, den: pd.Series) -> pd.Series:
    out = num / den.where(den > 0)
    return out.replace([np.inf, -np.inf], np.nan)


# ---------------------------------------------------------------- empirical Bayes


@dataclass(frozen=True)
class BetaPrior:
    """Prior strength k (pseudo-attempts); the prior mean is each season's league rate."""

    k: float


def fit_beta_prior(made: pd.Series, att: pd.Series, season: pd.Series) -> BetaPrior:
    """Method of moments on season-centred rates: between-player variance tau^2 is the spread
    of observed rates minus the binomial noise; k = m(1 - m) / tau^2 - 1."""
    ok = att > 0
    made, att, season = made[ok], att[ok], season[ok]
    league = (made.groupby(season).transform("sum")) / (att.groupby(season).transform("sum"))
    p = made / att
    resid = p - league
    noise = (league * (1 - league) / att).mean()
    tau2 = float(resid.var() - noise)
    m = float(league.mean())
    if tau2 <= 0:
        return BetaPrior(k=float("inf"))
    return BetaPrior(k=max(1.0, m * (1 - m) / tau2 - 1))


def shrink(made: pd.Series, att: pd.Series, league: pd.Series, prior: BetaPrior) -> pd.Series:
    if np.isinf(prior.k):
        return league.where(att > 0)
    return ((made + prior.k * league) / (att + prior.k)).where(att > 0)


def season_rate(made: pd.Series, att: pd.Series, season: pd.Series, mask: pd.Series) -> pd.Series:
    """League rate per season over the qualified population, broadcast to every row."""
    m = made.where(mask).groupby(season).sum()
    a = att.where(mask).groupby(season).sum()
    return season.map(m / a)


# ---------------------------------------------------------------- features


@dataclass
class Built:
    frame: pd.DataFrame  # one row per player-season: ids, meta, raw features
    z: pd.DataFrame  # z-scores (same index), cluster features only
    params: dict[str, Any]


def compute(df: pd.DataFrame, train_through: int) -> Built:
    df = df.copy()
    df["qualified"] = df["min"] >= QUALIFIED_MINUTES
    tracked = (df["season_id"] >= TRACKING_FIRST_SEASON) & df[
        ["drives", "potential_ast", "time_of_poss", "pull_up_fga", "catch_shoot_fga", "def_rim_fga"]
    ].notna().all(axis=1)
    df["tier"] = np.where(tracked, "full", "box")
    poss = df["poss"]
    raw = pd.DataFrame(index=df.index)

    # Shooting percentages: beta-binomial shrinkage, prior strength from training seasons only.
    tsa = df["fga"] + 0.44 * df["fta"]
    ts_made = df["pts"] / 2
    train = (df["season_id"] <= train_through) & df["qualified"]
    ts_prior = fit_beta_prior(ts_made[train], tsa[train], df["season_id"][train])
    ts_league = season_rate(ts_made, tsa, df["season_id"], df["qualified"])
    raw["ts_pct"] = shrink(ts_made, tsa, ts_league, ts_prior)

    rim_m, rim_a = df["def_rim_fgm"], df["def_rim_fga"]
    rim_train = train & tracked
    rim_prior = fit_beta_prior(rim_m[rim_train], rim_a[rim_train], df["season_id"][rim_train])
    rim_league = season_rate(rim_m, rim_a, df["season_id"], df["qualified"] & tracked)
    raw["rim_dfg_pct"] = shrink(rim_m, rim_a, rim_league, rim_prior).where(tracked)

    raw["pts_100"] = _div(df["pts"] * 100, poss)
    raw["fta_rate"] = _div(df["fta"], df["fga"])
    raw["fg3a_rate"] = _div(df["fg3a"], df["fga"])
    raw["usg_pct"] = df["usg_pct"]
    zones = df[["z_rim", "z_paint", "z_mid", "z_corner3", "z_ab3"]]
    zone_total = zones.sum(axis=1, min_count=1)
    for col, name in (
        ("z_rim", "rim_share"), ("z_paint", "paint_share"), ("z_mid", "mid_share"),
        ("z_corner3", "corner3_share"), ("z_ab3", "ab3_share"),
    ):  # fmt: skip
        raw[name] = _div(df[col], zone_total)
    raw["ast_pct"] = df["ast_pct"]
    raw["potential_ast_100"] = _div(df["potential_ast"] * 100, poss).where(tracked)
    raw["drives_100"] = _div(df["drives"] * 100, poss).where(tracked)
    raw["ball_share"] = _div(df["time_of_poss"], df["min"]).where(tracked)
    raw["pullup_share"] = _div(df["pull_up_fga"], df["fga"]).where(tracked)
    raw["catch_shoot_share"] = _div(df["catch_shoot_fga"], df["fga"]).where(tracked)
    raw["tov_pct"] = _div(df["tov"], df["fga"] + 0.44 * df["fta"] + df["tov"])
    raw["ast_tov"] = _div(df["ast"], df["tov"])
    raw["oreb_pct"] = df["oreb_pct"]
    raw["dreb_pct"] = df["dreb_pct"]
    raw["stl_100"] = _div(df["stl"] * 100, poss)
    raw["blk_100"] = _div(df["blk"] * 100, poss)
    raw["pf_100"] = _div(df["pf"] * 100, poss)
    raw["rim_dfga_100"] = _div(df["def_rim_fga"] * 100, poss).where(tracked)
    raw["age"] = df["age"]
    raw["height_in"] = df["height_in"]
    raw["weight_lb"] = df["weight_lb"]

    # Within-season z-scores against qualified players. AST/TOV is heavy-tailed: log first.
    zsrc = raw[list(CLUSTER_FEATURES)].copy()
    zsrc["ast_tov"] = np.log1p(zsrc["ast_tov"])
    q = df["qualified"]
    grp = df["season_id"]
    mean = zsrc.where(q).groupby(grp).transform("mean")
    std = zsrc.where(q).groupby(grp).transform("std")
    z = (zsrc - mean) / std.where(std > 0)

    # "age" is both a context feature and row metadata; it lives once, in the raw features.
    meta = df[["player_id", "season_id", "as_of_date", "tier", "qualified", "min", "poss"]]
    params = {
        "qualified_minutes": QUALIFIED_MINUTES,
        "train_through_season": train_through,
        "ts_prior_k": ts_prior.k,
        "rim_dfg_prior_k": rim_prior.k,
        "z_reference": "qualified players in the same season",
        "transforms": {"ast_tov": "log1p before z-scoring"},
    }
    return Built(pd.concat([meta, raw], axis=1), z, params)


def spec() -> dict[str, Any]:
    return {
        f.name: {"group": f.group, "tier": f.tier, "cluster": f.cluster, "definition": f.definition}
        for f in FEATURES
    }


def to_rows(built: Built, version: str = VERSION) -> list[dict[str, Any]]:
    out = []
    frame: list[dict[str, Any]] = built.frame.to_dict("records")  # type: ignore[assignment]
    zs: list[dict[str, Any]] = built.z.to_dict("records")  # type: ignore[assignment]
    for r, zr in zip(frame, zs, strict=True):
        raw = {f.name: round(float(r[f.name]), 6) for f in FEATURES if pd.notna(r[f.name])}
        z = {str(k): round(float(v), 5) for k, v in zr.items() if pd.notna(v)}
        out.append(
            {
                "feature_set_version": version,
                "player_id": int(r["player_id"]),
                "season_id": int(r["season_id"]),
                "as_of_date": r["as_of_date"],
                "tier": r["tier"],
                "qualified": bool(r["qualified"]),
                "minutes": round(float(r["min"]), 1),
                "possessions": None if pd.isna(r["poss"]) else round(float(r["poss"]), 1),
                "age": None if pd.isna(r["age"]) else float(r["age"]),
                "raw": raw,
                "z": z,
            }
        )
    return out
