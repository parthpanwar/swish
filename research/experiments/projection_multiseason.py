"""Multi-season rating target: possession-weighted mean SWISH-RAPM net over seasons t+1..t+3.

Single-season RAPM is too noisy for any model to beat Marcel by much (projections card). This
target averages three seasons, weighted by possessions, and needs >= MIN_POSS possessions in
total. It's also the horizon contract valuation needs.

Protocol: origin t, target window ending E = t+3. Validation windows end 2015-16..2023-24; the
stack weight is chosen there. Test windows end 2024-25 and 2025-26, scored once with the chosen
weight. Writes research/reports/projection_multiseason.json.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from research.experiments.projection_eval import (
    CACHE,
    MIN_TRAIN,
    STACK_WEIGHTS,
    TEST_TARGETS,
    VAL_TARGETS,
    stack,
)  # fmt: skip
from swish.models.projection import models as m
from swish.models.projection import panel as pn

H = 3
MIN_POSS = 1000.0
COL = "rating_m3"


def season_series(df: pd.DataFrame) -> pd.DataFrame:
    """Every (player, season) rating and possessions the panel knows, from lags and targets."""
    parts = [df[["player_id", "season_id", "net_l0", "poss_l0"]].set_axis(
        ["player_id", "season_id", "net", "poss"], axis=1)]  # fmt: skip
    for h in (1, 3):
        p = df[["player_id", "season_id", f"rating_h{h}", f"poss_h{h}"]].copy()
        p["season_id"] += h
        parts.append(p.set_axis(["player_id", "season_id", "net", "poss"], axis=1))
    s = pd.concat(parts).dropna(subset=["net", "poss"])
    return s.drop_duplicates(["player_id", "season_id"]).set_index(["player_id", "season_id"])


def add_target(df: pd.DataFrame) -> pd.DataFrame:
    s = season_series(df)
    num = np.zeros(len(df))
    den = np.zeros(len(df))
    for k in range(1, H + 1):
        keys = list(zip(df["player_id"], df["season_id"] + k, strict=True))
        net = s["net"].reindex(keys).to_numpy()
        poss = s["poss"].reindex(keys).to_numpy()
        ok = ~np.isnan(net) & ~np.isnan(poss)
        num[ok] += net[ok] * poss[ok]
        den[ok] += poss[ok]
    out = df.copy()
    out[COL] = np.where(den >= MIN_POSS, num / np.maximum(den, 1.0), np.nan)
    out["poss_m3"] = den
    return out


def evaluate(df: pd.DataFrame, ends: list[int], weight: float | None) -> dict[str, Any]:
    ys, gs, ms = [], [], []
    used = []
    for e in ends:
        t = e - H
        tr = df[(df.season_id + H <= t) & df[COL].notna()]
        te = df[(df.season_id == t) & df[COL].notna()]
        if len(tr) < MIN_TRAIN or te.empty:
            continue
        used.append(e)
        mar = m.Marcel(("net_l0", "net_l1", "net_l2"), ("poss_l0", "poss_l1", "poss_l2")).fit(
            tr, COL
        )
        ys.append(te[COL].to_numpy(dtype=float))
        ms.append(mar.predict(te))
        gs.append(m.QuantileGBM(pn.FEATURES).fit(tr, COL).predict(te))
    y, g, mq = np.concatenate(ys), np.vstack(gs), np.vstack(ms)
    res: dict[str, Any] = {"window_ends": used, "n": len(y)}
    if weight is None:
        scores = {w: m.crps(y, stack(g, mq, w)) for w in STACK_WEIGHTS}
        weight = min(scores, key=lambda w: scores[w])
        res["stack_weight_scores"] = {str(w): round(v, 4) for w, v in scores.items()}
    res["stack_weight"] = weight
    for name, qs in (("marcel", mq), ("gbm", g), ("stack", stack(g, mq, weight))):
        res[name] = {
            "crps": round(m.crps(y, qs), 4), "mae": round(m.mae(y, qs), 4),
            "coverage_80": round(m.coverage(y, qs), 4),
        }  # fmt: skip
    return res


def main() -> None:
    df = add_target(pd.read_parquet(CACHE))
    val = evaluate(df, [e for e in VAL_TARGETS if e - H >= 2012], None)
    test = evaluate(df, TEST_TARGETS, val["stack_weight"])
    report = {"target": COL, "min_poss": MIN_POSS, "validation": val, "test": test}
    Path("research/reports/projection_multiseason.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
