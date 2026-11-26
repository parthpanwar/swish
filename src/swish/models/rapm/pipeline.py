"""Point-in-time SWISH-RAPM windows, shared by evaluation (research/) and production (CLI).

A window ending in season t uses seasons t-YEARS+1 .. t with decay weights; its box prior is
fitted on plain-RAPM windows ending in seasons < t only.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from swish.models.rapm import fit as r
from swish.models.rapm import prior as pr

YEARS = 3


def window(st: pd.DataFrame, t: int, years: int = YEARS) -> pd.DataFrame:
    return st[(st.season_id <= t) & (st.season_id > t - years)]


def plain(
    st: pd.DataFrame, t: int, lam: float, decay: float, with_se: bool = False, years: int = YEARS
) -> r.Ratings:
    dsg = r.design(window(st, t, years), season_weights=r.season_weights(t, years, decay))
    return r.ridge(dsg, lam, with_se=with_se)


@dataclass
class TargetCache:
    """Plain-RAPM windows (with season possessions) reused as prior-training targets."""

    lam: float
    decay: float
    frames: dict[int, pd.DataFrame] = field(default_factory=dict)

    def through(self, st: pd.DataFrame, before: int) -> dict[int, pd.DataFrame]:
        first = int(st.season_id.min()) + 1  # a one-season window is too thin to learn from
        out = {}
        for s in range(first, before):
            if s not in self.frames:
                f = plain(st, s, self.lam, self.decay).frame()
                poss = pr.player_possessions(st, s)
                f["poss"] = f["player_id"].map(poss).fillna(0.0)
                self.frames[s] = f
            out[s] = self.frames[s]
        return out


def swish(
    st: pd.DataFrame,
    box: pd.DataFrame,
    t: int,
    lam: float,
    decay: float,
    alpha: float,
    targets: TargetCache,
    with_se: bool = False,
    years: int = YEARS,
) -> r.Ratings:
    """``years`` sets this window's length (1 = single-season rating, used as the projection
    target); the prior is always fitted on the standard 3-season plain windows."""
    prior = pr.fit_prior(box, targets.through(st, t), alpha=alpha)
    dsg = r.design(window(st, t, years), season_weights=r.season_weights(t, years, decay))
    return r.ridge(dsg, lam, prior=pr.prior_vector(prior, box, dsg.players, t), with_se=with_se)


def first_swish_season(st: pd.DataFrame) -> int:
    """The first season with at least one earlier window to fit the prior on."""
    return int(st.season_id.min()) + 2
