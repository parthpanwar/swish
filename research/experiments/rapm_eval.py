"""SWISH-RAPM evaluation: out-of-sample lineup prediction (docs/05 §5.3).

Rolling origin: ratings fitted on data through season t predict season t+1's regular-season
stints; score = possession-weighted RMSE of points per 100. Hyperparameters are chosen on the
validation origins only; the test origins (predicting 2024-25 and 2025-26) are reported once.

Models: league average, on/off (shrunk), plain ridge RAPM (zero prior), SWISH-RAPM (box prior).

Run: uv run python research/experiments/rapm_eval.py
Writes research/reports/rapm_eval.json. Not imported by src/.
"""

from __future__ import annotations

import argparse
import json
import time
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

from swish.db.engine import session_factory
from swish.models.rapm import fit as r
from swish.models.rapm import pipeline as pl
from swish.models.rapm import prior as pr

VALIDATION_ORIGINS = list(range(2013, 2023))  # predict 2014-15 .. 2023-24
TEST_ORIGINS = [2023, 2024]  # predict 2024-25, 2025-26
# Grid 1 (lam 1000-8000, alpha 1/10/100) put the best lam at the edge (8000) and showed alpha
# barely matters (research/reports/rapm_eval_grid1.json); grid 2 extends lam, chosen on
# validation only.
SWISH_LAMS = [3000, 5000, 8000, 12000, 20000, 35000, 60000]
SWISH_ALPHAS = [10.0, 100.0]


def score(rt: r.Ratings, st: pd.DataFrame, t: int) -> float:
    nxt = st[st.season_id == t + 1]
    return r.weighted_rmse(r.predict(rt, nxt), nxt)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="research/reports/rapm_eval.json")
    a = ap.parse_args()
    t0 = time.time()
    with session_factory().begin() as s:
        st = r.load_stints(s, 2010, 2025)
        box = pr.load_box(s, 2010, 2025)
    first = pl.first_swish_season(st)
    val_origins = [t for t in VALIDATION_ORIGINS if t >= first]

    def league(t: int) -> float:
        tr, nxt = pl.window(st, t, 1), st[st.season_id == t + 1]
        base = float(np.average(100 * tr.pts / tr.poss, weights=tr.poss))
        return r.weighted_rmse(np.full(len(nxt), base), nxt)

    lams, decays = [1000, 2000, 3000, 5000], [0.35, 0.5, 0.75]
    plain_grid = {
        (lam, dec): float(np.mean([score(pl.plain(st, t, lam, dec), st, t) for t in val_origins]))
        for lam, dec in product(lams, decays)
    }
    best_lam, best_decay = min(plain_grid, key=lambda k: plain_grid[k])
    targets = pl.TargetCache(best_lam, best_decay)

    swish_grid = {
        (lam, alpha): float(
            np.mean(
                [
                    score(pl.swish(st, box, t, lam, best_decay, alpha, targets), st, t)
                    for t in val_origins
                ]
            )
        )
        for lam, alpha in product(SWISH_LAMS, SWISH_ALPHAS)
    }
    s_lam, s_alpha = min(swish_grid, key=lambda k: swish_grid[k])

    def evaluate(origins: list[int]) -> dict[str, dict[str, float]]:
        return {
            str(t + 1): {
                "league_average": round(league(t), 4),
                "on_off": round(score(r.on_off(pl.window(st, t, 1)), st, t), 4),
                "plain_rapm": round(score(pl.plain(st, t, best_lam, best_decay), st, t), 4),
                "swish_rapm": round(
                    score(pl.swish(st, box, t, s_lam, best_decay, s_alpha, targets), st, t), 4
                ),
            }
            for t in origins
        }

    def means(block: dict[str, dict[str, float]]) -> dict[str, float]:
        keys = next(iter(block.values())).keys()
        return {k: round(float(np.mean([v[k] for v in block.values()])), 4) for k in keys}

    val, test = evaluate(val_origins), evaluate(TEST_ORIGINS)
    report = {
        "n_stints": len(st), "years_window": pl.YEARS,
        "plain_grid": {f"lam={k[0]},decay={k[1]}": round(v, 4) for k, v in plain_grid.items()},
        "best_plain": {"lam": best_lam, "decay": best_decay},
        "swish_grid": {f"lam={k[0]},alpha={k[1]}": round(v, 4) for k, v in swish_grid.items()},
        "best_swish": {"lam": s_lam, "alpha": s_alpha, "decay": best_decay},
        "validation": val, "validation_mean": means(val),
        "test": test, "test_mean": means(test),
        "seconds": round(time.time() - t0, 1),
    }  # fmt: skip
    Path(a.out).write_text(json.dumps(report, indent=2))
    keys = ("best_plain", "best_swish", "validation_mean", "test_mean", "seconds")
    print(json.dumps({k: report[k] for k in keys}, indent=2))


if __name__ == "__main__":
    main()
