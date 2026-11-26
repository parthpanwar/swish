"""Market curve on synthetic signings."""

from __future__ import annotations

import numpy as np
import pandas as pd

from swish.models.valuation.market import MarketCurve, cross_validated_mae


def test_curve_is_monotone_and_clipped() -> None:
    rng = np.random.default_rng(0)
    par = rng.uniform(-50, 400, 200)
    share = np.clip(0.05 + par / 1000 + rng.normal(0, 0.02, 200), 0.03, 0.35)
    c = MarketCurve().fit(par, share)
    grid = np.array([-200.0, 0.0, 100.0, 200.0, 300.0, 1000.0])
    out = c.share(grid)
    assert np.all(np.diff(out) >= 0)
    assert out[-1] <= 0.35 + 1e-9  # clipped at the observed top, not extrapolated
    cv = cross_validated_mae(pd.DataFrame({"par": par, "cap_share": share}))
    assert cv["mae_curve"] < cv["mae_flat"]
