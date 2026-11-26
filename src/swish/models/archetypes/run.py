"""Fit the archetype model and store it (``swish ml archetypes``).

Training: qualified (>= 500 min), full-tier player-seasons through ``train_through``. The held-out
test seasons (2024-25, 2025-26) and the season in progress are only *assigned*, never fitted.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.db.models.ml import ArchetypeDefinition, Model, PlayerArchetype
from swish.db.upsert import upsert
from swish.features.player_season import CLUSTER_FEATURES, VERSION
from swish.models.archetypes import fit

NAME = "archetypes"
TEST_SEASONS = (2024, 2025)


def load(session: Session) -> pd.DataFrame:
    rows = session.execute(
        text(
            "SELECT player_id, season_id, z FROM features.player_season_features "
            "WHERE feature_set_version = :v AND qualified AND tier = 'full' "
            "ORDER BY season_id, player_id"
        ),
        {"v": VERSION},
    ).all()
    ids = pd.DataFrame(
        [(r.player_id, r.season_id) for r in rows], columns=["player_id", "season_id"]
    )
    z = pd.DataFrame([r.z for r in rows])[list(CLUSTER_FEATURES)]
    return pd.concat([ids, z], axis=1)


@dataclass
class Fitted:
    model_id: int
    k: int
    metrics: dict[str, Any]
    centroids: dict[int, dict[str, float]]
    exemplars: dict[int, list[dict[str, Any]]]
    sizes: dict[int, int]


def run(session: Session, k: int, train_through: int, seed: int, code_version: str) -> Fitted:
    df = load(session)
    if df[list(CLUSTER_FEATURES)].isna().any().any():
        raise ValueError("qualified full-tier rows are missing cluster features")
    names: dict[int, str] = {
        int(pid): str(n)
        for pid, n in session.execute(text("SELECT player_id, full_name FROM ref.players"))
    }
    train = (df.season_id <= train_through).to_numpy()
    z = df[list(CLUSTER_FEATURES)]

    space = fit.fit_space(z[train], seed=seed)
    x = space.transform(z)
    gmm = fit.fit_gmm(x[train], k, seed)
    probs = gmm.predict_proba(x)
    main = probs.argmax(axis=1)

    meta = df[["player_id", "season_id"]]
    test = df.season_id.isin(TEST_SEASONS).to_numpy()
    ll_train = float(gmm.score(x[train]))
    ll_test = float(gmm.score(x[test])) if test.any() else float("nan")
    ts_train = fit.temporal_stability(
        meta[train], main[train], x[train], seasons=range(2013, train_through)
    )
    ts_all = fit.temporal_stability(meta, main, x)
    metrics: dict[str, Any] = {
        "n_train": int(train.sum()),
        "n_assigned": len(df),
        "train_seasons": [int(df.season_id[train].min()), train_through],
        "test_seasons": list(TEST_SEASONS),
        "pca_components": int(space.pca.n_components_),
        "pca_variance": round(float(space.pca.explained_variance_ratio_.sum()), 4),
        "bic_train": round(float(gmm.bic(x[train])), 1),
        "avg_loglik_train": round(ll_train, 4),
        "avg_loglik_test": round(ll_test, 4),
        "mean_max_membership_train": round(float(probs[train].max(axis=1).mean()), 4),
        "mean_max_membership_test": round(float(probs[test].max(axis=1).mean()), 4),
        "share_max_membership_below_0.5": round(float((probs.max(axis=1) < 0.5).mean()), 4),
        "method_comparison": fit.method_comparison(x[train], k, seed),
        "temporal_stability_train": asdict(ts_train),
        "temporal_stability_all": asdict(ts_all),
        "test_main_shares": {int(a): round(float((main[test] == a).mean()), 4) for a in range(k)},
        "train_main_shares": {int(a): round(float((main[train] == a).mean()), 4) for a in range(k)},
    }
    cents = fit.centroids(z[train].reset_index(drop=True), main[train], k)
    exem = fit.exemplars(meta[train].reset_index(drop=True), probs[train], names, k)
    recent = fit.exemplars(meta[test].reset_index(drop=True), probs[test], names, k, n=4)
    sizes = {a: int((main[train] == a).sum()) for a in range(k)}

    model = Model(
        name=NAME,
        version=f"gmm_full_k{k}_v1",
        feature_set_version=VERSION,
        trained_through_season=train_through,
        seed=seed,
        params={
            "k": k,
            "covariance": "full",
            "n_init": 4,
            "reg_covar": 1e-4,
            "pca_variance": fit.PCA_VARIANCE,
            "features": list(CLUSTER_FEATURES),
            "group_weights": [round(float(w), 4) for w in space.weights],
            "population": "qualified (>= 500 min), full tier",
            "selection": "lowest BIC among K in [6, 20] with median bootstrap ARI >= 0.6 "
            "(research/reports/archetypes_k_*.json)",
        },
        metrics=metrics,
        code_version=code_version,
    )
    session.add(model)
    session.flush()
    for a in range(k):
        session.add(
            ArchetypeDefinition(
                model_id=model.model_id, archetype_id=a, label=None, label_status="proposed",
                size=sizes[a], centroid=cents[a],
                exemplars=[*({**e, "split": "train"} for e in exem[a]),
                           *({**e, "split": "test"} for e in recent[a])],
            )
        )  # fmt: skip
    rows = [
        {
            "model_id": model.model_id,
            "player_id": int(meta.iloc[i].player_id),
            "season_id": int(meta.iloc[i].season_id),
            "archetype_id": a,
            "membership_prob": round(float(probs[i, a]), 4),
        }
        for i in range(len(df))
        for a in np.flatnonzero(probs[i] > fit.MEMBERSHIP_FLOOR)
    ]
    upsert(
        session, PlayerArchetype.__table__, rows,
        ["model_id", "player_id", "season_id", "archetype_id"], ["membership_prob"],
    )  # fmt: skip
    return Fitted(model.model_id, k, metrics, cents, exem, sizes)
