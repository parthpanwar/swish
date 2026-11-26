"""Archetype discovery (docs/05-ml-research-plan.md §5.2).

Pipeline: within-season feature z-scores -> feature-group weighting (each group counts equally)
-> PCA (90% variance) -> Gaussian mixture with full covariance (soft memberships).

Model selection: BIC over K, but a K is only eligible if it is **stable**: refit on bootstrap
resamples of the training seasons and require median adjusted Rand index >= 0.6 against the
reference fit. Labels are written afterwards from centroid profiles; they are never inputs.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score, silhouette_score
from sklearn.mixture import GaussianMixture

from swish.features.player_season import BY_NAME, CLUSTER_FEATURES

STABILITY_ARI = 0.6
PCA_VARIANCE = 0.90
MEMBERSHIP_FLOOR = 0.05


def group_weights(features: Sequence[str]) -> np.ndarray:
    """1/sqrt(n features in group): every group contributes equal variance."""
    groups = [BY_NAME[f].group for f in features]
    counts = np.array([groups.count(g) for g in groups], dtype=float)
    out: np.ndarray = 1 / np.sqrt(counts)
    return out


@dataclass
class Space:
    """The fitted embedding: weighting + PCA, fitted on training rows only."""

    features: tuple[str, ...]
    weights: np.ndarray
    pca: PCA

    def transform(self, z: pd.DataFrame) -> np.ndarray:
        x = z[list(self.features)].to_numpy(dtype=float) * self.weights
        out: np.ndarray = self.pca.transform(x)
        return out


def fit_space(
    z_train: pd.DataFrame, features: Sequence[str] = CLUSTER_FEATURES, seed: int = 0
) -> Space:
    w = group_weights(features)
    x = z_train[list(features)].to_numpy(dtype=float) * w
    pca = PCA(n_components=PCA_VARIANCE, svd_solver="full", random_state=seed).fit(x)
    return Space(tuple(features), w, pca)


def fit_gmm(x: np.ndarray, k: int, seed: int, n_init: int = 4) -> GaussianMixture:
    return GaussianMixture(
        n_components=k, covariance_type="full", n_init=n_init, random_state=seed, reg_covar=1e-4
    ).fit(x)


@dataclass
class KResult:
    k: int
    bic: float
    ari_median: float
    ari_p10: float
    silhouette: float
    davies_bouldin: float
    smallest_cluster_share: float

    @property
    def stable(self) -> bool:
        return self.ari_median >= STABILITY_ARI


def bootstrap_ari(
    x: np.ndarray, ref: GaussianMixture, k: int, n_boot: int, seed: int
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    ref_labels = ref.predict(x)
    aris = []
    for b in range(n_boot):
        idx = rng.integers(0, len(x), len(x))
        m = fit_gmm(x[idx], k, seed=seed + b + 1, n_init=1)
        aris.append(adjusted_rand_score(ref_labels, m.predict(x)))
    return np.array(aris)


def evaluate_k(x: np.ndarray, ks: Sequence[int], n_boot: int, seed: int) -> list[KResult]:
    out = []
    for k in ks:
        ref = fit_gmm(x, k, seed)
        labels = ref.predict(x)
        aris = bootstrap_ari(x, ref, k, n_boot, seed)
        out.append(
            KResult(
                k=k,
                bic=float(ref.bic(x)),
                ari_median=float(np.median(aris)),
                ari_p10=float(np.quantile(aris, 0.1)),
                silhouette=float(silhouette_score(x, labels, random_state=seed)),
                davies_bouldin=float(davies_bouldin_score(x, labels)),
                smallest_cluster_share=float(np.bincount(labels, minlength=k).min() / len(x)),
            )
        )
    return out


def choose_k(results: Sequence[KResult]) -> tuple[KResult, str]:
    stable = [r for r in results if r.stable]
    if stable:
        best = min(stable, key=lambda r: r.bic)
        return best, f"lowest BIC among K with median bootstrap ARI >= {STABILITY_ARI}"
    best = max(results, key=lambda r: r.ari_median)
    return best, f"NO K reached ARI {STABILITY_ARI}; chose the most stable K (fails the bar)"


def method_comparison(x: np.ndarray, k: int, seed: int) -> dict[str, dict[str, float]]:
    labels = {
        "gmm_full": fit_gmm(x, k, seed).predict(x),
        "kmeans": KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(x),
        "ward": AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(x),
    }
    return {
        name: {
            "silhouette": round(float(silhouette_score(x, lab, random_state=seed)), 4),
            "davies_bouldin": round(float(davies_bouldin_score(x, lab)), 4),
        }
        for name, lab in labels.items()
    }


@dataclass
class TemporalStability:
    pairs: int
    kept_main: float  # share of consecutive player-seasons keeping their main archetype
    kept_when_features_stable: float  # among the half with the smallest feature change
    kept_when_features_moved: float  # among the half with the largest feature change
    by_season: dict[int, float] = field(default_factory=dict)


def temporal_stability(
    meta: pd.DataFrame, main: np.ndarray, x: np.ndarray, seasons: Sequence[int] | None = None
) -> TemporalStability:
    """Players with qualified seasons t and t+1: does the main archetype persist, and does it
    change more when the player's features actually changed? (docs/05 §5.2)."""
    df = meta[["player_id", "season_id"]].copy()
    df["main"] = main
    df["row"] = np.arange(len(df))
    nxt = df.merge(
        df.assign(season_id=df.season_id - 1), on=["player_id", "season_id"], suffixes=("", "_n")
    )
    if seasons is not None:
        nxt = nxt[nxt.season_id.isin(seasons)]
    if nxt.empty:
        return TemporalStability(0, float("nan"), float("nan"), float("nan"))
    kept = (nxt["main"] == nxt["main_n"]).to_numpy()
    moved = np.linalg.norm(x[nxt["row"].to_numpy()] - x[nxt["row_n"].to_numpy()], axis=1)
    small = moved <= np.median(moved)
    by_season = {
        int(s): round(float(kept[(nxt.season_id == s).to_numpy()].mean()), 4)
        for s in sorted(nxt.season_id.unique())
    }
    return TemporalStability(
        pairs=len(nxt),
        kept_main=round(float(kept.mean()), 4),
        kept_when_features_stable=round(float(kept[small].mean()), 4),
        kept_when_features_moved=round(float(kept[~small].mean()), 4),
        by_season=by_season,
    )


def centroids(z: pd.DataFrame, main: np.ndarray, k: int) -> dict[int, dict[str, float]]:
    """Mean feature z-scores (unweighted, interpretable) of each archetype's main members."""
    out = {}
    for a in range(k):
        rows = z[main == a]
        out[a] = {f: round(float(rows[f].mean()), 3) for f in z.columns}
    return out


def exemplars(
    meta: pd.DataFrame, probs: np.ndarray, names: dict[int, str], k: int, n: int = 6
) -> dict[int, list[dict[str, Any]]]:
    """Highest-membership player-seasons per archetype (distinct players)."""
    out: dict[int, list[dict[str, Any]]] = {}
    for a in range(k):
        order = np.argsort(-probs[:, a])
        seen: set[int] = set()
        picks: list[dict[str, Any]] = []
        for i in order:
            pid = int(meta.iloc[i]["player_id"])
            if pid in seen:
                continue
            seen.add(pid)
            picks.append(
                {
                    "player_id": pid,
                    "name": names.get(pid, str(pid)),
                    "season_id": int(meta.iloc[i]["season_id"]),
                    "prob": round(float(probs[i, a]), 3),
                }
            )
            if len(picks) == n:
                break
        out[a] = picks
    return out


def summarize(results: Sequence[KResult]) -> list[dict[str, Any]]:
    return [
        {
            "k": r.k, "bic": round(r.bic, 1), "ari_median": round(r.ari_median, 4),
            "ari_p10": round(r.ari_p10, 4), "silhouette": round(r.silhouette, 4),
            "davies_bouldin": round(r.davies_bouldin, 4),
            "smallest_cluster_share": round(r.smallest_cluster_share, 4), "stable": r.stable,
        }
        for r in results
    ]  # fmt: skip
