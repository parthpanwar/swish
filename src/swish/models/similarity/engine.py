"""Player-season similarity (docs/05-ml-research-plan.md §5.4).

Space: the archetype feature space (within-season z-scores, each feature group weighted
equally) **without** PCA, so every distance can be split into per-group contributions and
per-feature gaps for explanations. Each player-season is a point; neighbours exclude the same
player. Metrics compared: weighted Euclidean and cosine.

Evaluation (proxy ground truth):
1. Self-retrieval: from player p's season t, is p's season t+1 among the top-k matches in the
   t+1 pool? (recall@5, recall@10)
2. Comparables utility: does the mean next-season change of the k neighbours predict the
   player's own next-season change better than an age-only baseline?
3. Archetype consistency: share of neighbours with the same main archetype.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd

from swish.features.player_season import BY_NAME, CLUSTER_FEATURES
from swish.models.archetypes.fit import group_weights

Metric = Literal["euclidean", "cosine"]


@dataclass
class Space:
    features: tuple[str, ...]
    weights: np.ndarray
    groups: tuple[str, ...]

    @classmethod
    def default(cls, features: Sequence[str] = CLUSTER_FEATURES) -> Space:
        return cls(
            tuple(features), group_weights(features), tuple(BY_NAME[f].group for f in features)
        )

    def embed(self, z: pd.DataFrame) -> np.ndarray:
        out: np.ndarray = z[list(self.features)].to_numpy(dtype=float) * self.weights
        return out


def distances(q: np.ndarray, pool: np.ndarray, metric: Metric) -> np.ndarray:
    """Distances from each query row to each pool row: shape [n_q, n_pool]."""
    if metric == "euclidean":
        sq = (q**2).sum(1)[:, None] + (pool**2).sum(1)[None, :] - 2 * q @ pool.T
        out: np.ndarray = np.sqrt(np.maximum(sq, 0))
        return out
    qn = q / np.linalg.norm(q, axis=1, keepdims=True)
    pn = pool / np.linalg.norm(pool, axis=1, keepdims=True)
    cos: np.ndarray = 1 - qn @ pn.T
    return cos


def neighbours(
    q: np.ndarray,
    q_players: np.ndarray,
    pool: np.ndarray,
    pool_players: np.ndarray,
    k: int,
    metric: Metric,
    exclude_same_player: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """(indices, distances) of the k nearest pool rows per query, nearest first."""
    d = distances(q, pool, metric)
    if exclude_same_player:
        d = np.where(q_players[:, None] == pool_players[None, :], np.inf, d)
    idx = np.argsort(d, axis=1)[:, :k]
    return idx, np.take_along_axis(d, idx, axis=1)


def explain(
    space: Space, a: np.ndarray, b: np.ndarray, za: pd.Series, zb: pd.Series
) -> dict[str, object]:
    """Squared-distance share by feature group, plus the closest and furthest features as
    signed z-score gaps (b - a)."""
    diff2 = (a - b) ** 2
    total = float(diff2.sum()) or 1.0
    groups: dict[str, float] = {}
    for g, v in zip(space.groups, diff2, strict=True):
        groups[g] = groups.get(g, 0.0) + float(v)
    gaps = {f: float(zb[f] - za[f]) for f in space.features}
    order = sorted(gaps, key=lambda f: abs(gaps[f]))
    return {
        "group_share": {g: round(v / total, 3) for g, v in groups.items()},
        "most_alike": [{"feature": f, "gap": round(gaps[f], 2)} for f in order[:3]],
        "most_different": [{"feature": f, "gap": round(gaps[f], 2)} for f in order[-3:][::-1]],
    }


@dataclass
class RetrievalResult:
    pairs: int
    recall_at_5: float
    recall_at_10: float
    median_rank: float


def self_retrieval(
    space: Space, df: pd.DataFrame, seasons: Sequence[int], metric: Metric
) -> RetrievalResult:
    """For each player with qualified seasons t and t+1: rank of their own t+1 among the t+1
    pool (same player allowed here, since that is the target)."""
    ranks = []
    for t in seasons:
        a, b = df[df.season_id == t], df[df.season_id == t + 1]
        common = sorted(set(a.player_id) & set(b.player_id))
        if not common or len(b) < 11:
            continue
        qa = a.set_index("player_id").loc[common]
        q = space.embed(qa)
        pool = space.embed(b)
        d = distances(q, pool, metric)
        target_col = {p: i for i, p in enumerate(b.player_id)}
        for row, p in enumerate(common):
            ranks.append(int((d[row] < d[row, target_col[p]]).sum()) + 1)
    arr = np.array(ranks)
    return RetrievalResult(
        pairs=len(arr),
        recall_at_5=round(float((arr <= 5).mean()), 4),
        recall_at_10=round(float((arr <= 10).mean()), 4),
        median_rank=float(np.median(arr)),
    )
