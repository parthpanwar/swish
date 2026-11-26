"""Basketball undervaluation (docs/05-ml-research-plan.md §5.7, first score).

value_s        = SWISH-RAPM net (window ending s) x player possessions in s / 100
                 = impact points added that season, vs an average player.
conventional_s = a linear model of value on what people notice: points, rebounds and assists
                 per game, minutes per game, games, team win %, age (All-Star history is not
                 in SWISH's data and is left out). Fitted on training seasons only.
undervaluation = value - conventional. Linear, so each player's per-feature contributions
                 (coef x (x - training mean)) are exact SHAP values; the top three are the drivers.

Usefulness test: does undervaluation in season t add information about value in t+3 (the first
non-overlapping RAPM window) beyond the conventional estimate? Incremental R^2 and coefficient,
on validation and test seasons.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, Ridge
from sqlalchemy import text
from sqlalchemy.orm import Session

CONVENTIONAL = ("ppg", "rpg", "apg", "mpg", "gp", "team_win_pct", "age")
MIN_MINUTES = 500.0

SQL = """
WITH team AS (
    SELECT l.player_id, g.season_id, l.franchise_id, count(*) AS n
    FROM stats.player_game_logs l JOIN stats.games g USING (game_id)
    WHERE g.season_type = 'regular' AND g.was_played
    GROUP BY 1, 2, 3
), main_team AS (
    SELECT DISTINCT ON (player_id, season_id) player_id, season_id, franchise_id
    FROM team ORDER BY player_id, season_id, n DESC
), wins AS (
    SELECT g.season_id, t.franchise_id, avg(t.won::int)::float AS win_pct
    FROM stats.team_game_logs t JOIN stats.games g USING (game_id)
    WHERE g.season_type = 'regular' AND g.was_played GROUP BY 1, 2
)
SELECT s.player_id, s.season_id, p.full_name AS name, s.gp, s.min::float AS minutes,
       s.pts, s.reb, s.ast, s.age::float AS age, w.win_pct AS team_win_pct,
       r.net::float AS net, r.possessions::float AS poss
FROM stats.player_season_stats s
JOIN ref.players p USING (player_id)
JOIN ml.player_ratings r ON r.player_id = s.player_id AND r.season_id = s.season_id
     AND r.model_id = :m
LEFT JOIN main_team mt ON mt.player_id = s.player_id AND mt.season_id = s.season_id
LEFT JOIN wins w ON w.season_id = s.season_id AND w.franchise_id = mt.franchise_id
WHERE s.franchise_id IS NULL AND s.season_type = 'regular' AND s.min >= :min
"""


def load(session: Session, rapm_model_id: int) -> pd.DataFrame:
    rows = session.execute(text(SQL), {"m": rapm_model_id, "min": MIN_MINUTES}).mappings()
    df = pd.DataFrame([dict(r) for r in rows])
    df["ppg"] = df["pts"] / df["gp"]
    df["rpg"] = df["reb"] / df["gp"]
    df["apg"] = df["ast"] / df["gp"]
    df["mpg"] = df["minutes"] / df["gp"]
    df["value"] = df["net"] * df["poss"] / 100
    return df


@dataclass
class Conventional:
    alpha: float = 1.0
    model: Ridge | None = None
    means: dict[str, float] = field(default_factory=dict)

    def fit(self, df: pd.DataFrame) -> Conventional:
        x = df[list(CONVENTIONAL)].fillna(df[list(CONVENTIONAL)].mean())
        self.means = {c: float(x[c].mean()) for c in CONVENTIONAL}
        self.model = Ridge(alpha=self.alpha).fit(x.to_numpy(dtype=float), df["value"])
        return self

    def _x(self, df: pd.DataFrame) -> np.ndarray:
        return df[list(CONVENTIONAL)].fillna(pd.Series(self.means)).to_numpy(dtype=float)

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        assert self.model is not None
        out: np.ndarray = self.model.predict(self._x(df))
        return out

    def contributions(self, df: pd.DataFrame) -> pd.DataFrame:
        """Exact per-feature contributions to the conventional estimate vs the training mean."""
        assert self.model is not None
        centred = self._x(df) - np.array([self.means[c] for c in CONVENTIONAL])
        return pd.DataFrame(centred * self.model.coef_, columns=list(CONVENTIONAL), index=df.index)


def score(df: pd.DataFrame, conv: Conventional) -> pd.DataFrame:
    out = df.copy()
    out["conventional"] = conv.predict(df)
    out["undervaluation"] = out["value"] - out["conventional"]
    return out


def incremental_r2(scored: pd.DataFrame, seasons: list[int], h: int = 3) -> dict[str, float]:
    """value_{t+h} ~ conventional_t (+ undervaluation_t): does the score add information?

    h defaults to 3 because value comes from 3-season RAPM windows: windows ending t and t+1
    share two seasons, which would inflate any h < 3 test."""
    nxt = scored[["player_id", "season_id", "value"]].copy()
    nxt["season_id"] -= h
    m = scored.merge(nxt, on=["player_id", "season_id"], suffixes=("", "_next"))
    m = m[m.season_id.isin(seasons)]
    y = m["value_next"].to_numpy()
    base = LinearRegression().fit(m[["conventional"]], y)
    full = LinearRegression().fit(m[["conventional", "undervaluation"]], y)
    r2b = float(base.score(m[["conventional"]], y))
    r2f = float(full.score(m[["conventional", "undervaluation"]], y))
    return {
        "pairs": len(m), "r2_conventional": round(r2b, 4), "r2_with_undervaluation": round(r2f, 4),
        "incremental_r2": round(r2f - r2b, 4),
        "coef_undervaluation": round(float(full.coef_[1]), 4),
    }  # fmt: skip
