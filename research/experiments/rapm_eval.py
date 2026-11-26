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
from swish.models.rapm import prior as pr

VALIDATION_ORIGINS = list(range(2013, 2023))  # predict 2014-15 .. 2023-24
TEST_ORIGINS = [2023, 2024]  # predict 2024-25, 2025-26
YEARS = 3


def window(st: pd.DataFrame, t: int, years: int) -> pd.DataFrame:
    return st[(st.season_id <= t) & (st.season_id > t - years)]


def plain(st: pd.DataFrame, t: int, lam: float, decay: float) -> r.Ratings:
    return r.ridge(
        r.design(window(st, t, YEARS), season_weights=r.season_weights(t, YEARS, decay)), lam
    )


def targets_through(
    st: pd.DataFrame,
    before: int,
    lam: float,
    decay: float,
    cache: dict[tuple[int, float, float], pd.DataFrame],
) -> dict[int, pd.DataFrame]:
    """Plain RAPM for windows ending in each season < ``before`` (with possessions)."""
    out = {}
    for s in sorted(st.season_id.unique()):
        if s >= before or s < st.season_id.min() + 1:
            continue
        key = (int(s), lam, decay)
        if key not in cache:
            f = plain(st, int(s), lam, decay).frame()
            poss = pr.player_possessions(st, int(s))
            f["poss"] = f["player_id"].map(poss).fillna(0.0)
            cache[key] = f
        out[int(s)] = cache[key]
    return out


def swish(
    st: pd.DataFrame,
    box: pd.DataFrame,
    t: int,
    lam: float,
    decay: float,
    alpha: float,
    cache: dict[tuple[int, float, float], pd.DataFrame],
) -> r.Ratings:
    prior = pr.fit_prior(box, targets_through(st, t, lam, decay, cache), alpha=alpha)
    dsg = r.design(window(st, t, YEARS), season_weights=r.season_weights(t, YEARS, decay))
    return r.ridge(dsg, lam, prior=pr.prior_vector(prior, box, dsg.players, t))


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
    report: dict[str, object] = {"n_stints": len(st), "years_window": YEARS}

    def league(t: int) -> float:
        tr = window(st, t, 1)
        nxt = st[st.season_id == t + 1]
        base = float(np.average(100 * tr.pts / tr.poss, weights=tr.poss))
        return r.weighted_rmse(np.full(len(nxt), base), nxt)

    def onoff(t: int) -> float:
        return score(r.on_off(window(st, t, 1)), st, t)

    # Plain RAPM grid on validation origins.
    lams, decays = [1000, 2000, 3000, 5000], [0.35, 0.5, 0.75]
    plain_grid = {}
    for lam, dec in product(lams, decays):
        plain_grid[(lam, dec)] = float(
            np.mean([score(plain(st, t, lam, dec), st, t) for t in VALIDATION_ORIGINS])
        )
    best_plain = min(plain_grid, key=lambda k: plain_grid[k])

    # SWISH-RAPM grid: prior targets use the best plain settings; tune ridge lam and prior alpha.
    cache: dict[tuple[int, float, float], pd.DataFrame] = {}
    swish_grid = {}
    for lam, alpha in product([1000, 2000, 3000, 5000, 8000], [1.0, 10.0, 100.0]):
        swish_grid[(lam, alpha)] = float(
            np.mean(
                [
                    score(swish(st, box, t, lam, best_plain[1], alpha, cache), st, t)
                    for t in VALIDATION_ORIGINS
                    if t > st.season_id.min() + 1
                ]
            )
        )
    best_swish = min(swish_grid, key=lambda k: swish_grid[k])

    def evaluate(origins: list[int]) -> dict[str, dict[str, float]]:
        out: dict[str, dict[str, float]] = {}
        for t in origins:
            out[str(t + 1)] = {
                "league_average": round(league(t), 4),
                "on_off": round(onoff(t), 4),
                "plain_rapm": round(score(plain(st, t, *best_plain), st, t), 4),
                "swish_rapm": round(
                    score(
                        swish(st, box, t, best_swish[0], best_plain[1], best_swish[1], cache), st, t
                    ),
                    4,
                ),
            }
        return out

    val = evaluate([t for t in VALIDATION_ORIGINS if t > st.season_id.min() + 1])
    test = evaluate(TEST_ORIGINS)

    def means(block: dict[str, dict[str, float]]) -> dict[str, float]:
        keys = next(iter(block.values())).keys()
        return {k: round(float(np.mean([v[k] for v in block.values()])), 4) for k in keys}

    report.update({
        "plain_grid": {f"lam={k[0]},decay={k[1]}": round(v, 4) for k, v in plain_grid.items()},
        "best_plain": {"lam": best_plain[0], "decay": best_plain[1]},
        "swish_grid": {f"lam={k[0]},alpha={k[1]}": round(v, 4) for k, v in swish_grid.items()},
        "best_swish": {"lam": best_swish[0], "alpha": best_swish[1], "decay": best_plain[1]},
        "validation": val, "validation_mean": means(val),
        "test": test, "test_mean": means(test),
        "seconds": round(time.time() - t0, 1),
    })  # fmt: skip
    Path(a.out).write_text(json.dumps(report, indent=2))
    print(
        json.dumps(
            {
                k: report[k]
                for k in ("best_plain", "best_swish", "validation_mean", "test_mean", "seconds")
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
