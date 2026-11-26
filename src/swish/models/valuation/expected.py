"""Expected points above replacement (PAR) over the next two seasons, age-aware.

The trade backtest found raw PAR (latest rate x recent availability) is about 2x
over-confident. This model regresses realised PAR on raw PAR and age, using only information
available at season s.

**Target:** mean PAR over seasons s+1 and s+2, wherever the player played; a season with no
rating counts 0 (out of the league or injured all year). This is the same definition as the
trade backtest.

**Features at s:**
- raw PAR = (SWISH-RAPM net, window ending s, minus replacement) x mean possessions over the
  last three rated seasons / 100;
- age, age squared, raw x age.

**Fit:** OLS on s <= 2019 (targets through 2021-22). Validation: s = 2020, 2021 (targets
through 2023-24). Test, opened once: s = 2022, 2023 (targets through 2025-26).

**Caveat:** ratings are 3-season windows, so the window ending s+1 overlaps the one ending s.
That overlap is shared with the backtest's target definition, so model-vs-baseline comparisons
are fair, but absolute fit is optimistic.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

AGE0 = 27.0
TRAIN_LAST = 2019
VAL = (2020, 2021)
TEST = (2022, 2023)


def frame(session: Session, rapm_model_id: int, replacement_net: float) -> pd.DataFrame:
    rows = session.execute(
        text(
            "SELECT r.player_id, r.season_id, r.net::float AS net, r.possessions::float AS poss,"
            " s.age::float AS age FROM ml.player_ratings r"
            " LEFT JOIN stats.player_season_stats s ON s.player_id = r.player_id"
            " AND s.season_id = r.season_id AND s.franchise_id IS NULL"
            " AND s.season_type = 'regular' WHERE r.model_id = :m"
        ),
        {"m": rapm_model_id},
    ).mappings()
    df = pd.DataFrame([dict(r) for r in rows]).sort_values(["player_id", "season_id"])
    df["par_season"] = (df["net"] - replacement_net) * df["poss"] / 100.0
    g = df.groupby("player_id")
    df["avail"] = g["poss"].transform(lambda x: x.rolling(3, min_periods=1).mean())
    df["raw"] = (df["net"] - replacement_net) * df["avail"] / 100.0
    nxt = df.set_index(["player_id", "season_id"])["par_season"]
    t1 = nxt.reindex(list(zip(df.player_id, df.season_id + 1, strict=True))).fillna(0.0)
    t2 = nxt.reindex(list(zip(df.player_id, df.season_id + 2, strict=True))).fillna(0.0)
    df["target"] = (t1.to_numpy() + t2.to_numpy()) / 2
    df["age"] = df["age"].fillna(df["age"].median())
    return df[df["poss"] > 500].reset_index(drop=True)


def _x(df: pd.DataFrame) -> np.ndarray:
    a = df["age"].to_numpy() - AGE0
    r = df["raw"].to_numpy()
    return np.column_stack([np.ones(len(df)), r, a, a * a, r * a])


@dataclass
class ExpectedPar:
    coef: np.ndarray

    @classmethod
    def fit(cls, df: pd.DataFrame) -> ExpectedPar:
        coef, *_ = np.linalg.lstsq(_x(df), df["target"].to_numpy(), rcond=None)
        return cls(coef)

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        out: np.ndarray = _x(df) @ self.coef
        return out

    def predict_one(self, raw: float, age: float) -> float:
        a = age - AGE0
        return float(np.array([1.0, raw, a, a * a, raw * a]) @ self.coef)


def evaluate(df: pd.DataFrame) -> dict[str, object]:
    tr = df[df.season_id <= TRAIN_LAST]
    m = ExpectedPar.fit(tr)
    out: dict[str, object] = {"coef": [round(float(c), 4) for c in m.coef], "n_train": len(tr)}
    for name, seasons in (("validation", VAL), ("test", TEST)):
        d = df[df.season_id.isin(seasons)]
        y = d["target"].to_numpy()

        def rmse(p: np.ndarray, y: np.ndarray = y) -> float:
            return round(float(np.sqrt(np.mean((y - p) ** 2))), 2)

        # baseline: raw PAR shrunk by the single factor that fits training best
        k = float((tr["raw"] * tr["target"]).sum() / (tr["raw"] ** 2).sum())
        out[name] = {
            "n": len(d), "rmse_model": rmse(m.predict(d)), "rmse_raw": rmse(d["raw"].to_numpy()),
            "rmse_shrunk_raw": rmse(k * d["raw"].to_numpy()), "shrink_k": round(k, 3),
        }  # fmt: skip
    return out
