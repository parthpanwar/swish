"""Similarity engine on synthetic player-seasons (no real data)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from swish.features.player_season import CLUSTER_FEATURES
from swish.models.similarity import engine as e


def seasons(n_players: int = 60, noise: float = 0.15, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base = rng.normal(0, 1, size=(n_players, len(CLUSTER_FEATURES)))
    rows = []
    for season in (2015, 2016):
        x = base + rng.normal(0, noise, size=base.shape)
        for p in range(n_players):
            rows.append(
                {
                    "player_id": p,
                    "season_id": season,
                    **dict(zip(CLUSTER_FEATURES, x[p], strict=True)),
                }
            )
    return pd.DataFrame(rows)


def test_stable_players_retrieve_their_own_next_season() -> None:
    df = seasons()
    res = e.self_retrieval(e.Space.default(), df, [2015], "euclidean")
    assert res.pairs == 60 and res.recall_at_5 > 0.95 and res.median_rank == 1


def test_neighbours_exclude_the_same_player_and_are_sorted() -> None:
    df = seasons()
    space = e.Space.default()
    x = space.embed(df)
    ids = df.player_id.to_numpy()
    idx, dist = e.neighbours(x, ids, x, ids, 5, "euclidean")
    assert not (ids[idx] == ids[:, None]).any()
    assert (np.diff(dist, axis=1) >= 0).all()


def test_explanation_shares_sum_to_one_and_gaps_are_signed() -> None:
    df = seasons()
    space = e.Space.default()
    x = space.embed(df)
    out = e.explain(space, x[0], x[1], df.iloc[0], df.iloc[1])
    assert abs(sum(out["group_share"].values()) - 1) < 0.01  # type: ignore[union-attr]
    worst = out["most_different"][0]  # type: ignore[index]
    f = worst["feature"]
    assert worst["gap"] == round(float(df.iloc[1][f] - df.iloc[0][f]), 2)
