"""Projection metrics and models on synthetic panels (no real data)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from swish.models.projection import models as m


def test_crps_and_coverage_from_quantiles() -> None:
    y = np.array([0.0, 1.0])
    exact = np.tile(np.array([0.0, 1.0])[:, None], (1, len(m.QUANTILES)))
    assert m.crps(y, exact) == 0.0 and m.coverage(y, exact) == 1.0
    wide = np.tile(np.linspace(-5, 5, len(m.QUANTILES)), (2, 1))
    narrow = np.tile(np.linspace(-0.5, 0.5, len(m.QUANTILES)), (2, 1))
    assert m.crps(y, narrow) < m.crps(y, wide)  # sharper and still centred scores better
    assert m.brier(np.array([1.0, 0.0]), np.array([1.0, 0.0])) == 0.0


def panel(n: int = 1500, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    talent = rng.normal(0, 2, n)
    age = rng.integers(20, 36, n).astype(float)
    df = pd.DataFrame({"age": age})
    for lag in (0, 1, 2):
        df[f"net_l{lag}"] = talent + rng.normal(0, 2, n)
        df[f"poss_l{lag}"] = rng.uniform(500, 5000, n)
        df[f"minutes_l{lag}"] = rng.uniform(200, 2800, n)
    df["target"] = talent - 0.2 * (age - 27).clip(0) + rng.normal(0, 2, n)
    return df


def test_marcel_regresses_to_the_mean_and_beats_last_season_alone() -> None:
    df = panel()
    tr, te = df.iloc[:1000], df.iloc[1000:]
    mar = m.Marcel(("net_l0", "net_l1", "net_l2"), ("poss_l0", "poss_l1", "poss_l2")).fit(
        tr, "target"
    )
    qs = mar.predict(te)
    y = te["target"].to_numpy()
    naive = np.tile(te["net_l0"].to_numpy()[:, None], (1, len(m.QUANTILES)))
    assert m.mae(y, qs) < m.mae(y, naive)
    assert 0.7 < m.coverage(y, qs) < 0.9
    assert mar.age_adj[34.0] < mar.age_adj[24.0]  # learned decline with age


def test_quantile_gbm_is_monotone_and_skips_empty_features() -> None:
    df = panel()
    df["empty"] = np.nan
    gbm = m.QuantileGBM(["age", "net_l0", "net_l1", "net_l2", "empty"], max_iter=50).fit(
        df, "target"
    )
    assert "empty" not in gbm.features
    qs = gbm.predict(df.iloc[:50])
    assert (np.diff(qs, axis=1) >= 0).all()


def test_survival_baseline_uses_age_and_minutes() -> None:
    df = panel()
    df["in"] = (df["minutes_l0"] > 1200).astype(float)
    base = m.SurvivalBaseline().fit(df, "in")
    p = base.predict(df)
    assert (
        p[df["minutes_l0"].to_numpy() > 2000].mean() > p[df["minutes_l0"].to_numpy() < 400].mean()
    )
    assert p.min() >= 0 and p.max() <= 1
    assert base.overall == pytest.approx(df["in"].mean())
