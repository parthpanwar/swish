"""Projection models and metrics (docs/05 §5.5).

- ``Marcel``: the standard bar. 5/4/3-weighted average of the last three seasons (weighted by
  possessions or minutes), regressed toward the mean with a fitted number of phantom
  possessions/minutes, plus a fitted age adjustment; intervals from training residual quantiles
  by playing-time bucket.
- ``QuantileGBM``: gradient-boosted quantile regression on lagged ratings, minutes, age, box
  features and archetype memberships (one model per quantile; crossings sorted out).
- ``Survival``: P(still in the league at t+h), gradient-boosted classifier vs an age x minutes
  rate table.

Metrics: CRPS approximated from the quantile set (2 x mean pinball loss), MAE of the median,
coverage of the 10-90% interval (target 80%, acceptable 75-85%), Brier score for survival.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

QUANTILES: tuple[float, ...] = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
WEIGHTS = (5.0, 4.0, 3.0)


# ---------------------------------------------------------------- metrics


def pinball(y: np.ndarray, q: np.ndarray, level: float) -> np.ndarray:
    d = y - q
    out: np.ndarray = np.maximum(level * d, (level - 1) * d)
    return out


def crps(y: np.ndarray, qs: np.ndarray, levels: Sequence[float] = QUANTILES) -> float:
    """CRPS approximated by 2 x the mean pinball loss over the quantile levels."""
    losses = [pinball(y, qs[:, i], lv).mean() for i, lv in enumerate(levels)]
    return float(2 * np.mean(losses))


def coverage(y: np.ndarray, qs: np.ndarray, lo: int = 0, hi: int = -1) -> float:
    return float(((y >= qs[:, lo]) & (y <= qs[:, hi])).mean())


def mae(y: np.ndarray, qs: np.ndarray) -> float:
    return float(np.abs(y - qs[:, len(QUANTILES) // 2]).mean())


def brier(y: np.ndarray, p: np.ndarray) -> float:
    return float(((p - y) ** 2).mean())


# ---------------------------------------------------------------- Marcel


def _age_bucket(age: pd.Series) -> pd.Series:
    return age.round().clip(19, 37)


def _bucket(x: pd.Series, edges: Sequence[float]) -> pd.Series:
    return pd.Series(np.searchsorted(np.asarray(edges), x.fillna(0).to_numpy()), index=x.index)


@dataclass
class Marcel:
    """``value``: lag columns of the quantity; ``weight``: lag columns of its playing time.
    For minutes, value and weight are the same columns (an unweighted 5/4/3 average)."""

    value: tuple[str, str, str]
    weight: tuple[str, str, str] | None
    k_grid: Sequence[float] = (0, 250, 500, 1000, 2000, 4000)
    k: float = 0.0
    mean: float = 0.0
    age_adj: dict[float, float] = field(default_factory=dict)
    edges: list[float] = field(default_factory=list)
    resid_q: dict[int, np.ndarray] = field(default_factory=dict)

    def _base(self, df: pd.DataFrame, k: float) -> np.ndarray:
        num = np.zeros(len(df))
        den = np.zeros(len(df))
        for w, vc, i in zip(WEIGHTS, self.value, range(3), strict=True):
            v = df[vc].to_numpy(dtype=float)
            pt = (
                df[self.weight[i]].to_numpy(dtype=float)
                if self.weight is not None
                else np.ones(len(df))
            )
            ok = ~np.isnan(v) & ~np.isnan(pt)
            num += np.where(ok, w * pt * v, 0)
            den += np.where(ok, w * pt, 0)
        if self.weight is None:
            # Unweighted average regressed toward the mean by k / (sum of weights + k).
            shrink = den / (den + k / 1000) if k else np.ones(len(df))
            avg = np.divide(num, den, out=np.full(len(df), self.mean), where=den > 0)
            out: np.ndarray = self.mean + shrink * (avg - self.mean)
            return out
        # No playing-time history and no shrinkage (k = 0): fall back to the mean, not 0/0.
        out = np.divide(
            num + k * self.mean, den + k, out=np.full(len(df), self.mean), where=(den + k) > 0
        )
        return out

    def fit(self, df: pd.DataFrame, target: str) -> Marcel:
        y = df[target].to_numpy(dtype=float)
        self.mean = float(np.nanmean(y)) if self.weight is None else 0.0
        best = min(self.k_grid, key=lambda k: float(np.nanmean(np.abs(y - self._base(df, k)))))
        self.k = float(best)
        base = self._base(df, self.k)
        resid = pd.Series(y - base, index=df.index)
        age = _age_bucket(df["age"])
        means = resid.groupby(age).mean()
        self.age_adj = dict(
            zip(means.index.astype(float), means.to_numpy(dtype=float), strict=True)
        )
        adj = age.map(self.age_adj).fillna(0).to_numpy()
        pt = df[self.weight[0] if self.weight else self.value[0]]
        self.edges = list(np.nanquantile(pt, [1 / 3, 2 / 3]))
        b = _bucket(pt, self.edges)
        r2 = y - base - adj
        self.resid_q = {int(k): np.quantile(r2[(b == k).to_numpy()], QUANTILES) for k in b.unique()}
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        base = (
            self._base(df, self.k) + _age_bucket(df["age"]).map(self.age_adj).fillna(0).to_numpy()
        )
        pt = df[self.weight[0] if self.weight else self.value[0]]
        b = _bucket(pt, self.edges).to_numpy()
        fallback = np.mean(list(self.resid_q.values()), axis=0)
        offs = np.vstack([self.resid_q.get(int(k), fallback) for k in b])
        out: np.ndarray = base[:, None] + offs
        return out


# ---------------------------------------------------------------- gradient boosting


def usable(df: pd.DataFrame, features: Sequence[str]) -> list[str]:
    """Features with at least one value in the training rows (e.g. ratings two seasons back
    do not exist yet for the earliest origins); the same list is used at prediction."""
    return [f for f in features if df[f].notna().any()]


@dataclass
class QuantileGBM:
    features: Sequence[str]
    max_iter: int = 300
    learning_rate: float = 0.05
    max_depth: int = 3
    min_samples_leaf: int = 40
    seed: int = 0
    models: list[HistGradientBoostingRegressor] = field(default_factory=list)

    weight: str | None = None  # column of training-row weights (e.g. target possessions)
    offset: str | None = None  # residual mode: model target - offset, add it back at predict

    def fit(self, df: pd.DataFrame, target: str) -> QuantileGBM:
        self.features = usable(df, self.features)
        x = df[list(self.features)].to_numpy(dtype=float)
        y = df[target].to_numpy(dtype=float)
        if self.offset is not None:
            y = y - df[self.offset].to_numpy(dtype=float)
        w = None if self.weight is None else df[self.weight].fillna(0).to_numpy(dtype=float)
        self.models = [
            HistGradientBoostingRegressor(
                loss="quantile", quantile=q, max_iter=self.max_iter,
                learning_rate=self.learning_rate, max_depth=self.max_depth,
                min_samples_leaf=self.min_samples_leaf, random_state=self.seed,
            ).fit(x, y, sample_weight=w)
            for q in QUANTILES
        ]  # fmt: skip
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        x = df[list(self.features)].to_numpy(dtype=float)
        qs = np.column_stack([m.predict(x) for m in self.models])
        if self.offset is not None:
            qs = qs + df[self.offset].to_numpy(dtype=float)[:, None]
        out: np.ndarray = np.sort(qs, axis=1)  # no crossing quantiles
        return out


# ---------------------------------------------------------------- survival


@dataclass
class SurvivalBaseline:
    """P(in league) by rounded age x minutes tercile, from training rows."""

    table: dict[tuple[float, int], float] = field(default_factory=dict)
    edges: list[float] = field(default_factory=list)
    overall: float = 0.0

    def fit(self, df: pd.DataFrame, target: str) -> SurvivalBaseline:
        self.edges = list(np.nanquantile(df["minutes_l0"], [1 / 3, 2 / 3]))
        key = list(zip(_age_bucket(df["age"]), _bucket(df["minutes_l0"], self.edges), strict=True))
        rates = (
            pd.Series(df[target].to_numpy(), index=pd.MultiIndex.from_tuples(key))
            .groupby(level=[0, 1])
            .mean()
        )
        self.table = {}
        for k, v in rates.items():
            pair: tuple[float, int] = k  # type: ignore[assignment]
            self.table[(float(pair[0]), int(pair[1]))] = float(v)
        self.overall = float(df[target].mean())
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        key = zip(_age_bucket(df["age"]), _bucket(df["minutes_l0"], self.edges), strict=True)
        return np.array([self.table.get(k, self.overall) for k in key])


@dataclass
class Survival:
    features: Sequence[str]
    seed: int = 0
    model: HistGradientBoostingClassifier | None = None

    def fit(self, df: pd.DataFrame, target: str) -> Survival:
        self.features = usable(df, self.features)
        self.model = HistGradientBoostingClassifier(
            max_iter=200, learning_rate=0.05, max_depth=3, min_samples_leaf=40,
            random_state=self.seed,
        )  # fmt: skip
        x = df[list(self.features)].to_numpy(dtype=float)
        self.model = self.model.fit(x, df[target].to_numpy(dtype=int))
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        assert self.model is not None
        out: np.ndarray = self.model.predict_proba(df[list(self.features)].to_numpy(dtype=float))[
            :, 1
        ]
        return out
