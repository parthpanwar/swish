"""Multi-season sim on a synthetic league: Phase 5 speed target and league balance."""

from __future__ import annotations

import time

import numpy as np
import pandas as pd

from swish.models.franchise.multiseason import AGE_BINS, Roster, simulate
from swish.models.team_strength.model import Calibration


def _league() -> Roster:
    rng = np.random.default_rng(1)
    rows = []
    for t in range(30):
        for k in range(15):
            rows.append(
                {
                    "player_id": t * 100 + k,
                    "franchise_id": t + 1,
                    "net": rng.normal(0, 2),
                    "w": rng.uniform(200, 2500),
                    "age": rng.uniform(20, 34),
                    "last_season": 2026 + int(rng.integers(0, 4)),
                }
            )
    teams = pd.DataFrame({"franchise_id": range(1, 31), "abbr": [f"T{i:02d}" for i in range(30)]})
    n = len(AGE_BINS)
    return Roster(pd.DataFrame(rows), teams, -0.5, Calibration(0.0, 0.8, 3.6), 13.5,
                  np.zeros(n), np.full(n, 1.3), 2026)  # fmt: skip


def test_ten_seasons_ten_thousand_iterations_under_60s_and_balanced() -> None:
    r = _league()
    t0 = time.time()
    res = simulate(r, seasons=10, iters=10_000)
    assert time.time() - t0 < 60
    for h in (1, 10):
        med = [x["wins_p50"] for x in res["rows"] if x["horizon"] == h]
        assert abs(np.mean(med) - 41) < 1.5
    assert all(x["speculative"] == (x["horizon"] > 3) for x in res["rows"])
