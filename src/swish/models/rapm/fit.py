"""SWISH-RAPM: regularised adjusted plus-minus (docs/05-ml-research-plan.md §5.3).

Each lineup stint gives two observations, one per team on offence:

    100 * pts / poss  =  b0 + sum(O_i for the 5 on offence) - sum(D_j for the 5 on defence)

weighted by possessions, so ``O`` is points added per 100 possessions on offence and ``D`` is
points *prevented* per 100 on defence (positive = good). Ridge shrinks each player toward a
prior: zero for plain RAPM, a box-score prediction for SWISH-RAPM. Multi-season windows weight
older seasons by ``decay ** age``.

Validation (§5.3): out-of-sample lineup prediction. Ratings fitted on data through season t
predict season t+1's stints; the score is possession-weighted RMSE of points per 100.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import sparse
from sqlalchemy import text
from sqlalchemy.orm import Session

STINT_SQL = """
SELECT g.season_id, s.player_ids AS off, s.opp_player_ids AS def,
       s.pts_for::float AS pts, s.possessions::float AS poss
FROM stats.lineup_stints s
JOIN stats.games g USING (game_id)
WHERE g.season_type = 'regular' AND g.season_id BETWEEN :first AND :last
  AND s.quality_flag = 'ok' AND s.possessions > 0
"""


def load_stints(session: Session, first: int, last: int) -> pd.DataFrame:
    """One row per team-stint on offence (each stint is stored once per team)."""
    rows = session.execute(text(STINT_SQL), {"first": first, "last": last}).all()
    return pd.DataFrame(rows, columns=["season_id", "off", "def", "pts", "poss"])


@dataclass
class Design:
    x: sparse.csr_matrix  # [n_obs, 2 * n_players]: O columns then D columns
    y: np.ndarray  # points per 100 possessions
    w: np.ndarray  # possessions (times season decay)
    players: list[int]  # column order for O and for D


def design(
    stints: pd.DataFrame,
    players: Sequence[int] | None = None,
    season_weights: Mapping[int, float] | None = None,
) -> Design:
    if players is None:
        players = sorted({p for col in ("off", "def") for ids in stints[col] for p in ids})
    index = {p: i for i, p in enumerate(players)}
    n_p = len(players)
    rows, cols, vals = [], [], []
    for r, (off, dfn) in enumerate(zip(stints["off"], stints["def"], strict=True)):
        for p in off:
            if (i := index.get(p)) is not None:
                rows.append(r)
                cols.append(i)
                vals.append(1.0)
        for p in dfn:
            if (i := index.get(p)) is not None:
                rows.append(r)
                cols.append(n_p + i)
                vals.append(-1.0)
    x = sparse.csr_matrix((vals, (rows, cols)), shape=(len(stints), 2 * n_p))
    w = stints["poss"].to_numpy(dtype=float)
    if season_weights is not None:
        w = w * stints["season_id"].map(season_weights).fillna(0).to_numpy(dtype=float)
    y = 100 * stints["pts"].to_numpy(dtype=float) / stints["poss"].to_numpy(dtype=float)
    return Design(x, y, w, list(players))


@dataclass
class Ratings:
    players: list[int]
    o: np.ndarray
    d: np.ndarray
    intercept: float
    se_o: np.ndarray | None = None
    se_d: np.ndarray | None = None

    def frame(self) -> pd.DataFrame:
        df = pd.DataFrame({"player_id": self.players, "o": self.o, "d": self.d})
        df["net"] = df["o"] + df["d"]
        if self.se_o is not None and self.se_d is not None:
            df["se_o"], df["se_d"] = self.se_o, self.se_d
        return df


def ridge(
    dsg: Design, lam: float, prior: np.ndarray | None = None, with_se: bool = False
) -> Ratings:
    """Weighted ridge toward ``prior`` (length 2 * n_players; zeros = plain RAPM).

    Solved in closed form: (X'WX + lam I) beta = X'W(y - b0 - X prior), with the intercept b0
    the weighted mean residual (not penalised), iterated twice. Standard errors come from the
    Bayesian-ridge reading: Var(beta) ~ sigma^2 (X'WX + lam I)^-1."""
    n = dsg.x.shape[1]
    prior = np.zeros(n) if prior is None else prior
    xw = dsg.x.T.multiply(dsg.w).tocsr()  # X'W
    a = (xw @ dsg.x + lam * sparse.identity(n)).tocsc()
    b0 = float(np.average(dsg.y - dsg.x @ prior, weights=dsg.w))
    for _ in range(2):
        rhs = xw @ (dsg.y - b0 - dsg.x @ prior)
        delta = sparse.linalg.spsolve(a, rhs)
        b0 = float(np.average(dsg.y - dsg.x @ (prior + delta), weights=dsg.w))
    beta = prior + delta
    n_p = len(dsg.players)
    se_o = se_d = None
    if with_se:
        resid = dsg.y - b0 - dsg.x @ beta
        sigma2 = float(np.average(resid**2, weights=dsg.w) * dsg.w.mean())
        inv_diag = _diag_of_inverse(a)
        se = np.sqrt(sigma2 * inv_diag)
        se_o, se_d = se[:n_p], se[n_p:]
    return Ratings(dsg.players, beta[:n_p], beta[n_p:], b0, se_o, se_d)


def _diag_of_inverse(a: sparse.csc_matrix) -> np.ndarray:
    """Diagonal of A^-1 via dense inversion (A is a few thousand square)."""
    dense = a.toarray()
    return np.diag(np.linalg.inv(dense))


def predict(ratings: Ratings, stints: pd.DataFrame) -> np.ndarray:
    """Points per 100 for each stint; players without a rating count as 0 (league average)."""
    o = dict(zip(ratings.players, ratings.o, strict=True))
    d = dict(zip(ratings.players, ratings.d, strict=True))
    return np.array(
        [
            ratings.intercept + sum(o.get(p, 0.0) for p in off) - sum(d.get(p, 0.0) for p in dfn)
            for off, dfn in zip(stints["off"], stints["def"], strict=True)
        ]
    )


def weighted_rmse(pred: np.ndarray, stints: pd.DataFrame) -> float:
    y = 100 * stints["pts"].to_numpy(dtype=float) / stints["poss"].to_numpy(dtype=float)
    w = stints["poss"].to_numpy(dtype=float)
    return float(np.sqrt(np.average((y - pred) ** 2, weights=w)))


def season_weights(last: int, years: int, decay: float) -> dict[int, float]:
    return {last - k: decay**k for k in range(years)}


def on_off(stints: pd.DataFrame, shrink_poss: float = 2000.0) -> Ratings:
    """Baseline: each player's on-court offence and defence vs league average, shrunk toward
    zero by ``poss / (poss + shrink_poss)``. No adjustment for teammates or opponents."""
    y = 100 * stints["pts"] / stints["poss"]
    league = float(np.average(y, weights=stints["poss"]))
    acc: dict[int, list[float]] = {}
    for off, dfn, pts, poss in zip(
        stints["off"], stints["def"], stints["pts"], stints["poss"], strict=True
    ):
        for p in off:
            a = acc.setdefault(p, [0.0, 0.0, 0.0, 0.0])
            a[0] += pts
            a[1] += poss
        for p in dfn:
            a = acc.setdefault(p, [0.0, 0.0, 0.0, 0.0])
            a[2] += pts
            a[3] += poss
    players = sorted(acc)
    o, d = [], []
    for p in players:
        pf, po, pa, pd_ = acc[p]
        o.append((100 * pf / po - league) * po / (po + shrink_poss) / 5 if po else 0.0)
        d.append((league - 100 * pa / pd_) * pd_ / (pd_ + shrink_poss) / 5 if pd_ else 0.0)
    return Ratings(players, np.array(o), np.array(d), league)
