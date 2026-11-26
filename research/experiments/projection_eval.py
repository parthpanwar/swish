"""Projection evaluation (docs/05 §5.5): rating, minutes and in-league at h = 1 and 3.

Rolling origin: for origin t, train on panel rows with s + h <= t (targets already observed by
season t), predict rows with origin t. Validation origins predict seasons 2015-16 .. 2023-24;
the test predicts 2024-25 and 2025-26 (reported once).

Run: uv run python research/experiments/projection_eval.py
Writes research/reports/projection_eval.json and data/cache/projection_panel.parquet.
Not imported by src/.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from swish.db.engine import session_factory
from swish.models.projection import models as m
from swish.models.projection import panel as pn

HORIZONS = (1, 3)
VAL_TARGETS = list(range(2015, 2024))  # target seasons for validation
TEST_TARGETS = [2024, 2025]
CACHE = Path("data/cache/projection_panel.parquet")
MIN_TRAIN = 300  # skip origins with too few observed targets to train on


def build_panel(refresh: bool) -> pd.DataFrame:
    if CACHE.exists() and not refresh:
        return pd.read_parquet(CACHE)
    report = json.loads(Path("research/reports/rapm_eval.json").read_text())
    st = pn.RatingSettings(
        lam=float(report["best_swish"]["lam"]), decay=float(report["best_swish"]["decay"]),
        alpha=float(report["best_swish"]["alpha"]), prior_lam=float(report["best_plain"]["lam"]),
    )  # fmt: skip
    with session_factory().begin() as s:
        ratings = pn.season_ratings(s, 2012, 2025, st)
        minutes = pn.season_minutes(s, 2010, 2025)
        box = pn.box_and_archetypes(s, 2010, 2025)
    df = pn.build(ratings, minutes, box, HORIZONS)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(CACHE)
    return df


STACK_WEIGHTS = (0.25, 0.5, 0.75)  # weight on the GBM; the rest on Marcel


def stack(gbm: np.ndarray, marcel: np.ndarray, w: float) -> np.ndarray:
    out: np.ndarray = np.sort(w * gbm + (1 - w) * marcel, axis=1)
    return out


def evaluate(
    df: pd.DataFrame, h: int, targets: list[int], weights: dict[str, float] | None = None
) -> dict[str, Any]:
    """Scores Marcel, GBM and the stack. With ``weights`` None (validation) every stack weight
    is scored and the best is reported as chosen; on test the given weights are used."""
    acc: dict[str, dict[str, list[np.ndarray]]] = {
        k: {"y": [], "marcel": [], "gbm": [], "age": []} for k in ("rating", "minutes")
    }
    surv: dict[str, list[np.ndarray]] = {"y": [], "base": [], "gbm": []}
    used: list[int] = []
    for target_season in targets:
        t = target_season - h
        train = df[df.season_id + h <= t]
        test = df[df.season_id == t]
        if train.empty or test.empty:
            continue
        for name, col, mcols, wcols in (
            ("rating", f"rating_h{h}", ("net_l0", "net_l1", "net_l2"),
             ("poss_l0", "poss_l1", "poss_l2")),
            ("minutes", f"minutes_h{h}", ("minutes_l0", "minutes_l1", "minutes_l2"), None),
        ):  # fmt: skip
            tr = train[train[col].notna()]
            te = test[test[col].notna()]
            if len(tr) < MIN_TRAIN or te.empty:
                continue
            marcel = m.Marcel(mcols, wcols).fit(tr, col)
            gbm = m.QuantileGBM(pn.FEATURES).fit(tr, col)
            acc[name]["y"].append(te[col].to_numpy(dtype=float))
            acc[name]["marcel"].append(marcel.predict(te))
            acc[name]["gbm"].append(gbm.predict(te))
            acc[name]["age"].append(te["age"].to_numpy(dtype=float))
        col = f"in_league_h{h}"
        if len(train) < MIN_TRAIN:
            continue
        used.append(target_season)
        base = m.SurvivalBaseline().fit(train, col)
        gbm_s = m.Survival(pn.FEATURES).fit(train, col)
        surv["y"].append(test[col].to_numpy(dtype=float))
        surv["base"].append(base.predict(test))
        surv["gbm"].append(gbm_s.predict(test))
    out: dict[str, Any] = {"target_seasons": used}
    for name, a in acc.items():
        y = np.concatenate(a["y"])
        age = np.concatenate(a["age"])
        res: dict[str, Any] = {"n": len(y)}
        g, mc = np.vstack(a["gbm"]), np.vstack(a["marcel"])
        cands = {"marcel": mc, "gbm": g}
        if weights is None:
            scores = {w: m.crps(y, stack(g, mc, w)) for w in STACK_WEIGHTS}
            chosen = min(scores, key=lambda w: scores[w])
            res["stack_weight_scores"] = {str(w): round(v, 4) for w, v in scores.items()}
        else:
            chosen = weights[name]
        res["stack_weight"] = chosen
        cands["stack"] = stack(g, mc, chosen)
        for model, qs in cands.items():
            res[model] = {
                "crps": round(m.crps(y, qs), 4), "mae": round(m.mae(y, qs), 4),
                "coverage_80": round(m.coverage(y, qs), 4),
                "crps_by_age": {
                    label: round(m.crps(y[mask], qs[mask]), 4)
                    for label, mask in (("<=23", age <= 23), ("24-29", (age > 23) & (age < 30)),
                                        (">=30", age >= 30))
                    if mask.any()
                },
            }  # fmt: skip
        out[name] = res
    y = np.concatenate(surv["y"])
    out["in_league"] = {
        "n": len(y), "rate": round(float(y.mean()), 4),
        "brier_baseline": round(m.brier(y, np.concatenate(surv["base"])), 4),
        "brier_gbm": round(m.brier(y, np.concatenate(surv["gbm"])), 4),
    }  # fmt: skip
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="rebuild the panel")
    a = ap.parse_args()
    t0 = time.time()
    df = build_panel(a.refresh)
    report: dict[str, Any] = {"panel_rows": len(df), "features": list(pn.FEATURES)}
    for h in HORIZONS:
        val = evaluate(df, h, [s for s in VAL_TARGETS if s - h >= 2012])
        chosen = {k: float(val[k]["stack_weight"]) for k in ("rating", "minutes")}
        report[f"h{h}"] = {"validation": val, "test": evaluate(df, h, TEST_TARGETS, chosen)}
    report["seconds"] = round(time.time() - t0, 1)
    Path("research/reports/projection_eval.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "features"}, indent=1))


if __name__ == "__main__":
    main()
