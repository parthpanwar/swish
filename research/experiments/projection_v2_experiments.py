"""Rating projection v2 experiments: VALIDATION seasons only (target seasons 2015-16..2023-24).

Variants of the GBM half of the stack (Marcel unchanged), each re-stacked with weights
{0.25, 0.5, 0.75}:
  base      v1 GBM
  A         training rows weighted by target possessions
  B         Marcel median as a feature
  C         residual boosting on top of the Marcel median
  D         comparables feature: mean (rating_h - net_l0) of the 30 nearest box-z player-seasons
            whose h-season outcome was known by the row's season (point-in-time)
  and combinations. Writes research/reports/projection_v2_experiments.json. The test seasons
are not touched here.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from research.experiments.projection_eval import CACHE, MIN_TRAIN, VAL_TARGETS, stack
from swish.features.player_season import BOX_CLUSTER_FEATURES
from swish.models.archetypes.fit import group_weights
from swish.models.projection import models as m
from swish.models.projection import panel as pn

K_COMP = 30
WEIGHTS = (0.25, 0.5, 0.75)


def comparables(df: pd.DataFrame, h: int) -> np.ndarray:
    """Point-in-time comparables delta for every row."""
    zc = [f"z_{f}" for f in BOX_CLUSTER_FEATURES]
    x = df[zc].fillna(0.0).to_numpy(dtype=float) * group_weights(BOX_CLUSTER_FEATURES)
    delta = (df[f"rating_h{h}"] - df["net_l0"]).to_numpy(dtype=float)
    season = df["season_id"].to_numpy()
    out = np.full(len(df), np.nan)
    for s in np.unique(season):
        q = np.flatnonzero(season == s)
        pool = np.flatnonzero((season + h <= s) & ~np.isnan(delta))
        if len(pool) < K_COMP:
            continue
        d = ((x[q, None, :] - x[None, pool, :]) ** 2).sum(-1)
        nn = np.argsort(d, axis=1)[:, :K_COMP]
        out[q] = delta[pool][nn].mean(axis=1)
    return out


def run(df: pd.DataFrame, h: int) -> dict[str, Any]:
    col = f"rating_h{h}"
    df = df.copy()
    df["comp"] = comparables(df, h)
    variants = {
        "base": {}, "A": {"w": True}, "B": {"mfeat": True}, "C": {"resid": True},
        "D": {"comp": True}, "AC": {"w": True, "resid": True}, "AD": {"w": True, "comp": True},
        "CD": {"resid": True, "comp": True}, "ACD": {"w": True, "resid": True, "comp": True},
        "ABD": {"w": True, "mfeat": True, "comp": True},
    }  # fmt: skip
    preds: dict[str, list[np.ndarray]] = {v: [] for v in variants}
    ys, marcels = [], []
    for ts in [s for s in VAL_TARGETS if s - h >= 2012]:
        t = ts - h
        tr = df[(df.season_id + h <= t) & df[col].notna()].copy()
        te = df[(df.season_id == t) & df[col].notna()].copy()
        if len(tr) < MIN_TRAIN or te.empty:
            continue
        mar = m.Marcel(("net_l0", "net_l1", "net_l2"), ("poss_l0", "poss_l1", "poss_l2")).fit(
            tr, col
        )
        mq_te = mar.predict(te)
        tr["marcel_med"] = mar.predict(tr)[:, len(m.QUANTILES) // 2]
        te["marcel_med"] = mq_te[:, len(m.QUANTILES) // 2]
        ys.append(te[col].to_numpy())
        marcels.append(mq_te)
        for name, v in variants.items():
            feats = list(pn.FEATURES)
            if v.get("mfeat") or v.get("resid"):
                feats.append("marcel_med")
            if v.get("comp"):
                feats.append("comp")
            gbm = m.QuantileGBM(
                feats, weight=f"poss_h{h}" if v.get("w") else None,
                offset="marcel_med" if v.get("resid") else None,
            ).fit(tr, col)  # fmt: skip
            preds[name].append(gbm.predict(te))
    y = np.concatenate(ys)
    mq = np.vstack(marcels)
    out: dict[str, Any] = {"n": len(y), "marcel": round(m.crps(y, mq), 4)}
    for name in variants:
        g = np.vstack(preds[name])
        best = min(WEIGHTS, key=lambda w: m.crps(y, stack(g, mq, w)))
        s = stack(g, mq, best)
        out[name] = {
            "gbm_alone": round(m.crps(y, g), 4), "stack_weight": best,
            "stack_crps": round(m.crps(y, s), 4), "stack_cov": round(m.coverage(y, s), 4),
        }  # fmt: skip
    return out


def main() -> None:
    df = pd.read_parquet(CACHE)
    report = {f"h{h}": run(df, h) for h in (1, 3)}
    Path("research/reports/projection_v2_experiments.json").write_text(json.dumps(report, indent=1))
    for h, r in report.items():
        print(h, "n", r["n"], "marcel", r["marcel"])
        for k, v in r.items():
            if isinstance(v, dict):
                print("  ", k, v)


if __name__ == "__main__":
    main()
