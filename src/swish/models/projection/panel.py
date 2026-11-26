"""Point-in-time projection panel (docs/05-ml-research-plan.md §5.5).

One row per (player, origin season t) for players with >= MIN_MINUTES in t. Features use
seasons <= t only; targets are season t+h:

- ``rating``: single-season SWISH-RAPM net (points per 100 vs average; the box prior for season
  s is fitted on windows ending before s), only where the player played in t+h.
- ``minutes``: regular-season minutes in t+h (0 if he did not play).
- ``in_league``: played any regular-season minutes in t+h.

Players who leave the league have no rating target; that is not missing at random, which is
why ``in_league`` is modelled separately (survivorship, §5.5).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.features.player_season import BOX_CLUSTER_FEATURES, VERSION
from swish.models.rapm import fit as r
from swish.models.rapm import pipeline as pl
from swish.models.rapm import prior as pr

MIN_MINUTES = 200.0
N_ARCHETYPES = 7
LAGS = (0, 1, 2)


@dataclass(frozen=True)
class RatingSettings:
    lam: float
    decay: float
    alpha: float
    prior_lam: float


def season_ratings(
    session: Session, first: int, last: int, settings: RatingSettings
) -> pd.DataFrame:
    """Single-season SWISH-RAPM (o, d, net) and possessions per player-season."""
    st = r.load_stints(session, 2010, last)
    box = pr.load_box(session, 2010, last)
    targets = pl.TargetCache(settings.prior_lam, settings.decay)
    out = []
    for s in range(max(first, pl.first_swish_season(st)), last + 1):
        rt = pl.swish(st, box, s, settings.lam, settings.decay, settings.alpha, targets, years=1)
        f = rt.frame()
        poss = pr.player_possessions(st, s)
        f["poss"] = f["player_id"].map(poss).fillna(0.0)
        f = f[f["poss"] > 0]
        f["season_id"] = s
        out.append(f[["player_id", "season_id", "o", "d", "net", "poss"]])
    return pd.concat(out, ignore_index=True)


def season_minutes(session: Session, first: int, last: int) -> pd.DataFrame:
    rows = session.execute(
        text(
            """
            SELECT s.player_id, s.season_id, s.min::float AS minutes, s.age::float AS age,
                   p.draft_number, p.from_year
            FROM stats.player_season_stats s JOIN ref.players p USING (player_id)
            WHERE s.franchise_id IS NULL AND s.season_type = 'regular'
              AND s.season_id BETWEEN :a AND :b
            """
        ),
        {"a": first, "b": last},
    ).all()
    return pd.DataFrame(
        rows, columns=["player_id", "season_id", "minutes", "age", "draft_number", "from_year"]
    )


def box_and_archetypes(session: Session, first: int, last: int) -> pd.DataFrame:
    rows = session.execute(
        text(
            "SELECT player_id, season_id, z FROM features.player_season_features "
            "WHERE feature_set_version = :v AND season_id BETWEEN :a AND :b"
        ),
        {"v": VERSION, "a": first, "b": last},
    ).all()
    z = pd.DataFrame([x.z for x in rows]).reindex(columns=list(BOX_CLUSTER_FEATURES))
    ids = pd.DataFrame(
        [(x.player_id, x.season_id) for x in rows], columns=["player_id", "season_id"]
    )
    df = pd.concat([ids, z.add_prefix("z_")], axis=1)
    arche = session.execute(
        text(
            "SELECT player_id, season_id, archetype_id, membership_prob::float AS p "
            "FROM ml.player_archetypes WHERE model_id = (SELECT model_id FROM ml.models "
            "WHERE name = 'archetypes' AND status = 'production' ORDER BY model_id DESC LIMIT 1)"
        )
    ).all()
    a = pd.DataFrame(arche, columns=["player_id", "season_id", "archetype_id", "p"])
    wide = a.pivot_table(index=["player_id", "season_id"], columns="archetype_id", values="p")
    wide = wide.reindex(columns=range(N_ARCHETYPES)).add_prefix("arch_").reset_index()
    return df.merge(wide, on=["player_id", "season_id"], how="left")


def build(
    ratings: pd.DataFrame,
    minutes: pd.DataFrame,
    box: pd.DataFrame,
    horizons: Sequence[int] = (1, 3),
) -> pd.DataFrame:
    """Rows: players with >= MIN_MINUTES in origin t. Columns: features (suffix _l0/_l1/_l2 =
    seasons t, t-1, t-2) and targets ``{target}_h{h}``."""
    base = minutes[minutes["minutes"] >= MIN_MINUTES][
        ["player_id", "season_id", "minutes", "age", "draft_number", "from_year"]
    ].rename(columns={"minutes": "minutes_l0"})
    rt = ratings.set_index(["player_id", "season_id"])
    mn = minutes.set_index(["player_id", "season_id"])["minutes"]
    keys_by_lag = {
        lag: list(zip(base["player_id"], base["season_id"] - lag, strict=True)) for lag in LAGS
    }
    for lag in LAGS:
        keys = keys_by_lag[lag]
        for col in ("net", "o", "d", "poss"):
            base[f"{col}_l{lag}"] = rt[col].reindex(keys).to_numpy()
        if lag:
            base[f"minutes_l{lag}"] = mn.reindex(keys).to_numpy()
    base["years_in_league"] = base["season_id"] - base["from_year"]
    base = base.merge(box, on=["player_id", "season_id"], how="left")
    arch_cols = [f"arch_{i}" for i in range(N_ARCHETYPES)]
    base["has_archetype"] = base[arch_cols].notna().any(axis=1).astype(float)
    base[arch_cols] = base[arch_cols].fillna(0.0)
    for h in horizons:
        keys = list(zip(base["player_id"], base["season_id"] + h, strict=True))
        played = mn.reindex(keys).to_numpy()
        base[f"minutes_h{h}"] = np.nan_to_num(played, nan=0.0)
        base[f"in_league_h{h}"] = (np.nan_to_num(played, nan=0.0) > 0).astype(float)
        base[f"rating_h{h}"] = rt["net"].reindex(keys).to_numpy()
        base[f"poss_h{h}"] = rt["poss"].reindex(keys).to_numpy()
    return base.drop(columns=["from_year"])


FEATURES: tuple[str, ...] = (
    "age", "years_in_league", "draft_number",
    *(f"{c}_l{lag}" for lag in LAGS for c in ("net", "o", "d", "poss", "minutes")),
    *(f"z_{f}" for f in BOX_CLUSTER_FEATURES),
    *(f"arch_{i}" for i in range(N_ARCHETYPES)), "has_archetype",
)  # fmt: skip
