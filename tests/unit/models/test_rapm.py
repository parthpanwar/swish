"""SWISH-RAPM on synthetic lineups with known true ratings (no real data)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from swish.models.rapm import fit as r


def synthetic(
    n_stints: int = 6000, n_players: int = 40, seed: int = 0
) -> tuple[pd.DataFrame, dict[int, float], dict[int, float]]:
    rng = np.random.default_rng(seed)
    true_o = {p: float(rng.normal(0, 3)) for p in range(n_players)}
    true_d = {p: float(rng.normal(0, 2)) for p in range(n_players)}
    rows = []
    for _ in range(n_stints):
        ten = rng.choice(n_players, 10, replace=False)
        off, dfn = sorted(ten[:5].tolist()), sorted(ten[5:].tolist())
        poss = int(rng.integers(2, 12))
        rate = 110 + sum(true_o[p] for p in off) - sum(true_d[p] for p in dfn)
        pts = rng.normal(rate * poss / 100, 0.9 * np.sqrt(poss))
        rows.append({"season_id": 2020, "off": off, "def": dfn, "pts": pts, "poss": float(poss)})
    return pd.DataFrame(rows), true_o, true_d


def test_ridge_recovers_true_offence_and_defence() -> None:
    st, true_o, true_d = synthetic()
    rt = r.ridge(r.design(st), lam=50)
    est = rt.frame().set_index("player_id")
    assert np.corrcoef(est["o"], [true_o[p] for p in est.index])[0, 1] > 0.8
    assert np.corrcoef(est["d"], [true_d[p] for p in est.index])[0, 1] > 0.8
    # Ratings are relative to the average player: any common offset in the true ratings moves
    # into the intercept (five players on each side).
    offset = 5 * (np.mean(list(true_o.values())) - np.mean(list(true_d.values())))
    assert rt.intercept == pytest.approx(110 + offset, abs=1.0)


def test_prior_pulls_estimates_toward_it_and_se_shrinks_with_data() -> None:
    st, _, _ = synthetic(n_stints=300)
    dsg = r.design(st)
    plain = r.ridge(dsg, lam=5000)
    pulled = r.ridge(dsg, lam=5000, prior=np.full(2 * len(dsg.players), 4.0))
    assert pulled.o.mean() > plain.o.mean() + 2  # heavy shrinkage toward +4
    small = r.ridge(dsg, lam=50, with_se=True)
    big = r.ridge(r.design(synthetic(n_stints=6000)[0]), lam=50, with_se=True)
    assert small.se_o is not None and big.se_o is not None
    assert big.se_o.mean() < small.se_o.mean()


def test_predict_uses_zero_for_unrated_players_and_scores_out_of_sample() -> None:
    st, _, _ = synthetic(n_stints=8000, seed=1)
    train, test = st.iloc[:6000], st.iloc[6000:]
    rt = r.ridge(r.design(train), lam=50)
    base = np.full(len(test), rt.intercept)
    assert r.weighted_rmse(r.predict(rt, test), test) < r.weighted_rmse(base, test)
    unknown = pd.DataFrame(
        [{"season_id": 2020, "off": [999], "def": [998], "pts": 1.0, "poss": 1.0}]
    )
    assert r.predict(rt, unknown)[0] == pytest.approx(rt.intercept)


def test_season_decay_weights_and_on_off_baseline() -> None:
    assert r.season_weights(2020, 3, 0.5) == {2020: 1.0, 2019: 0.5, 2018: 0.25}
    st, true_o, _ = synthetic(seed=2)
    oo = r.on_off(st, shrink_poss=0)
    est = dict(zip(oo.players, oo.o, strict=True))
    assert np.corrcoef(list(est.values()), [true_o[p] for p in est])[0, 1] > 0.5
