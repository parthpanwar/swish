"""Box-score prior for SWISH-RAPM (docs/05 §5.3): an SPM-style regression of earlier seasons'
plain RAPM on box-score features, used as the value ridge shrinks toward.

Point-in-time: the prior for a window ending in season t is fitted only on (box features,
plain RAPM) pairs from seasons < t, and applied to each player's most recent box features in
seasons <= t. Box-tier features only, so it covers every season from 2010-11.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.features.player_season import BOX_CLUSTER_FEATURES, VERSION

PRIOR_FEATURES = (*BOX_CLUSTER_FEATURES, "log_minutes")
MIN_POSS_FOR_TRAINING = 1500.0  # player-seasons with fewer RAPM possessions are too noisy


def load_box(session: Session, first: int, last: int) -> pd.DataFrame:
    rows = session.execute(
        text(
            "SELECT player_id, season_id, minutes::float AS minutes, z "
            "FROM features.player_season_features WHERE feature_set_version = :v "
            "AND season_id BETWEEN :a AND :b"
        ),
        {"v": VERSION, "a": first, "b": last},
    ).all()
    z = pd.DataFrame([r.z for r in rows])
    df = pd.DataFrame(
        {"player_id": [r.player_id for r in rows], "season_id": [r.season_id for r in rows],
         "minutes": [r.minutes for r in rows]}
    )  # fmt: skip
    df = pd.concat([df, z.reindex(columns=list(BOX_CLUSTER_FEATURES))], axis=1)
    df["log_minutes"] = np.log1p(df["minutes"])
    df[list(BOX_CLUSTER_FEATURES)] = df[list(BOX_CLUSTER_FEATURES)].fillna(0.0)
    return df


@dataclass
class BoxPrior:
    model_o: Ridge
    model_d: Ridge
    trained_on: list[int]

    def predict(self, box: pd.DataFrame) -> pd.DataFrame:
        x = box[list(PRIOR_FEATURES)].to_numpy(dtype=float)
        return pd.DataFrame(
            {"player_id": box["player_id"].to_numpy(), "o": self.model_o.predict(x),
             "d": self.model_d.predict(x)}
        )  # fmt: skip


def fit_prior(
    box: pd.DataFrame,
    targets: Mapping[int, pd.DataFrame],
    alpha: float = 10.0,
) -> BoxPrior:
    """``targets[s]`` = plain RAPM (player_id, o, d, poss) for the window ending in season s.
    Rows weighted by possessions; only player-seasons with enough possessions are used."""
    parts = []
    for s, t in targets.items():
        t = t[t["poss"] >= MIN_POSS_FOR_TRAINING]
        parts.append(t.merge(box[box.season_id == s], on="player_id"))
    data = pd.concat(parts, ignore_index=True)
    x = data[list(PRIOR_FEATURES)].to_numpy(dtype=float)
    w = data["poss"].to_numpy(dtype=float)
    mo = Ridge(alpha=alpha).fit(x, data["o"].to_numpy(dtype=float), sample_weight=w)
    md = Ridge(alpha=alpha).fit(x, data["d"].to_numpy(dtype=float), sample_weight=w)
    return BoxPrior(mo, md, sorted(targets))


def prior_vector(
    prior: BoxPrior, box: pd.DataFrame, players: Sequence[int], through: int
) -> np.ndarray:
    """[O priors..., D priors...] for ``players``, from each player's latest box season <= t.
    Players with no box row get 0 (league average)."""
    latest = (
        box[box.season_id <= through]
        .sort_values("season_id")
        .drop_duplicates("player_id", keep="last")
    )
    pred = prior.predict(latest).set_index("player_id")
    idx = pd.Index(list(players))
    o = pred["o"].reindex(idx).fillna(0.0).to_numpy()
    d = pred["d"].reindex(idx).fillna(0.0).to_numpy()
    return np.concatenate([o, d])


def player_possessions(stints: pd.DataFrame, season_id: int) -> dict[int, float]:
    """Offensive possessions per player in one season (for weighting prior training rows)."""
    out: dict[int, float] = {}
    s = stints[stints.season_id == season_id]
    for off, poss in zip(s["off"], s["poss"], strict=True):
        for p in off:
            out[p] = out.get(p, 0.0) + float(poss)
    return out
