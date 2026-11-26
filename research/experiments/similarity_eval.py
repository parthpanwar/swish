"""Similarity evaluation (docs/05 §5.4): self-retrieval, comparables utility, archetype
consistency, for weighted Euclidean vs cosine. Validation origins 2013-14..2022-23 (t -> t+1);
test origins 2023-24 and 2024-25 (predicting 2024-25, 2025-26), reported once.

Run: uv run python research/experiments/similarity_eval.py
Writes research/reports/similarity_eval.json. Not imported by src/.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import text

from swish.db.engine import session_factory
from swish.features.player_season import CLUSTER_FEATURES, VERSION
from swish.models.similarity import engine as e

VALIDATION = list(range(2013, 2023))
TEST = [2023, 2024]
TARGETS = ("pts_100", "ts_pct", "usg_pct")  # next-season change, raw units
K = 10  # neighbours for retrieval and archetype consistency
K_UTILITY = 30  # chosen on validation: blend of 30 neighbours and the age baseline


def load() -> tuple[pd.DataFrame, dict[tuple[int, int], int]]:
    with session_factory().begin() as s:
        rows = s.execute(
            text(
                "SELECT player_id, season_id, age::float AS age, raw, z "
                "FROM features.player_season_features WHERE feature_set_version = :v "
                "AND qualified AND tier = 'full' ORDER BY season_id, player_id"
            ),
            {"v": VERSION},
        ).all()
        arche = {
            (p, se): a
            for p, se, a in s.execute(
                text(
                    "SELECT DISTINCT ON (player_id, season_id) player_id, season_id, archetype_id "
                    "FROM ml.player_archetypes WHERE model_id = 1 "
                    "ORDER BY player_id, season_id, membership_prob DESC"
                )
            )
        }
    z = pd.DataFrame([r.z for r in rows])[list(CLUSTER_FEATURES)]
    raw = pd.DataFrame([r.raw for r in rows])[list(TARGETS)].add_prefix("raw_")
    ids = pd.DataFrame(
        [(r.player_id, r.season_id, r.age) for r in rows], columns=["player_id", "season_id", "age"]
    )
    return pd.concat([ids, z, raw], axis=1), arche


def changes(df: pd.DataFrame) -> pd.DataFrame:
    nxt = df[["player_id", "season_id", *(f"raw_{t}" for t in TARGETS)]].copy()
    nxt["season_id"] -= 1
    m = df.merge(nxt, on=["player_id", "season_id"], suffixes=("", "_next"))
    for t in TARGETS:
        m[f"d_{t}"] = m[f"raw_{t}_next"] - m[f"raw_{t}"]
    return m


def utility(df: pd.DataFrame, origins: list[int], metric: e.Metric) -> dict[str, dict[str, float]]:
    """MAE of predicted next-season change: neighbours' mean change vs age-bucket mean change.
    Neighbour pool and age means use only seasons < t (point-in-time)."""
    space = e.Space.default()
    ch = changes(df)
    out: dict[str, list[float]] = {f"{t}_{m}": [] for t in TARGETS for m in ("knn", "age", "blend")}
    for t in origins:
        q = ch[ch.season_id == t]
        pool = ch[ch.season_id < t]
        if q.empty or len(pool) < K_UTILITY:
            continue
        idx, _ = e.neighbours(
            space.embed(q), q.player_id.to_numpy(), space.embed(pool), pool.player_id.to_numpy(),
            K_UTILITY, metric,
        )  # fmt: skip
        age_bucket = pool.groupby(pool.age.round())
        for tgt in TARGETS:
            actual = q[f"d_{tgt}"].to_numpy()
            knn = pool[f"d_{tgt}"].to_numpy()[idx].mean(axis=1)
            age_mean = age_bucket[f"d_{tgt}"].mean()
            age_pred = q.age.round().map(age_mean).fillna(pool[f"d_{tgt}"].mean()).to_numpy()
            out[f"{tgt}_knn"].extend(np.abs(actual - knn))
            out[f"{tgt}_age"].extend(np.abs(actual - age_pred))
            out[f"{tgt}_blend"].extend(np.abs(actual - (knn + age_pred) / 2))
    return {
        tgt: {
            "mae_knn": round(float(np.mean(out[f"{tgt}_knn"])), 5),
            "mae_age_baseline": round(float(np.mean(out[f"{tgt}_age"])), 5),
            "mae_blend": round(float(np.mean(out[f"{tgt}_blend"])), 5),
        }
        for tgt in TARGETS
    }


def consistency(df: pd.DataFrame, arche: dict[tuple[int, int], int], metric: e.Metric) -> float:
    space = e.Space.default()
    x = space.embed(df)
    idx, _ = e.neighbours(x, df.player_id.to_numpy(), x, df.player_id.to_numpy(), K, metric)
    keys = list(zip(df.player_id, df.season_id, strict=True))
    main = np.array([arche.get(k, -1) for k in keys])
    return round(float((main[idx] == main[:, None]).mean()), 4)


def main() -> None:
    df, arche = load()
    space = e.Space.default()
    report: dict[str, object] = {"k": K, "k_utility": K_UTILITY, "n": len(df)}
    for metric in ("euclidean", "cosine"):
        report[metric] = {
            "validation": {
                "self_retrieval": vars(e.self_retrieval(space, df, VALIDATION, metric)),
                "comparables_utility": utility(df, VALIDATION, metric),
            },
            "archetype_consistency_all": consistency(df, arche, metric),
        }
    best: e.Metric = max(
        ("euclidean", "cosine"),
        key=lambda m: report[m]["validation"]["self_retrieval"]["recall_at_10"],  # type: ignore[index]
    )
    report["chosen_metric"] = best
    report["test"] = {
        "self_retrieval": vars(e.self_retrieval(space, df, TEST, best)),
        "comparables_utility": utility(df, TEST, best),
    }
    Path("research/reports/similarity_eval.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
