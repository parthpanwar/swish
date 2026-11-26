"""Feature set v1 on synthetic, response-shaped inputs (no real data)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from swish.features import player_season as ps


def frame(n: int = 40, seasons: tuple[int, ...] = (2012, 2020), seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    pid = 1
    for season in seasons:
        for _ in range(n):
            fga = int(rng.integers(200, 1200))
            fta = int(fga * rng.uniform(0.1, 0.4))
            tracked = season >= ps.TRACKING_FIRST_SEASON
            rows.append(
                {
                    "player_id": pid, "season_id": season, "as_of_date": None,
                    "min": float(rng.integers(300, 2800)), "gp": 70, "age": 25.0,
                    "pts": int(fga * rng.uniform(1.0, 1.3) + fta * 0.75),
                    "fga": fga, "fta": fta, "fg3a": int(fga * rng.uniform(0, 0.6)),
                    "ast": int(rng.integers(20, 500)), "tov": int(rng.integers(10, 200)),
                    "stl": 40, "blk": 20, "pf": 120, "poss": float(rng.integers(800, 5000)),
                    "usg_pct": 0.2, "ast_pct": 0.15, "oreb_pct": 0.05, "dreb_pct": 0.15,
                    "z_rim": 100.0, "z_paint": 50.0, "z_mid": 50.0, "z_corner3": 25.0,
                    "z_ab3": 75.0,
                    "potential_ast": 200.0 if tracked else None,
                    "drives": 300.0 if tracked else None,
                    "time_of_poss": 100.0 if tracked else None,
                    "pull_up_fga": 100.0 if tracked else None,
                    "catch_shoot_fga": 100.0 if tracked else None,
                    "def_rim_fgm": float(rng.integers(20, 120)) if tracked else None,
                    "def_rim_fga": 200.0 if tracked else None,
                    "height_in": 78.0, "weight_lb": 210.0,
                }
            )  # fmt: skip
            pid += 1
    return pd.DataFrame(rows)


def test_rates_shares_and_tiers() -> None:
    b = ps.compute(frame(), train_through=2015)
    f = b.frame
    r = f.iloc[0]
    df = frame()
    assert r["pts_100"] == pytest.approx(df.iloc[0]["pts"] * 100 / df.iloc[0]["poss"])
    shares = ["rim_share", "paint_share", "mid_share", "corner3_share", "ab3_share"]
    assert f[shares].sum(axis=1).round(9).eq(1).all()
    assert r["rim_share"] == pytest.approx(100 / 300)
    # Tracking features exist only for tracked seasons; before coverage they are absent.
    assert set(f.loc[f.season_id == 2012, "tier"]) == {"box"}
    assert f.loc[f.season_id == 2012, "drives_100"].isna().all()
    assert set(f.loc[f.season_id == 2020, "tier"]) == {"full"}


def test_z_scores_are_within_season_against_qualified() -> None:
    b = ps.compute(frame(), train_through=2015)
    q = b.frame.qualified
    for season in (2012, 2020):
        z = b.z[q & (b.frame.season_id == season)]["pts_100"]
        assert z.mean() == pytest.approx(0, abs=1e-9) and z.std() == pytest.approx(1)


def test_prior_is_fitted_on_training_seasons_only() -> None:
    base = ps.compute(frame(), train_through=2015).params["ts_prior_k"]
    # Change only the test season's data: the prior must not move.
    df = frame()
    df["pts"] = df["pts"].astype(float)
    df.loc[df.season_id == 2020, "pts"] *= 1.3
    moved = ps.compute(df, train_through=2015).params["ts_prior_k"]
    assert moved == pytest.approx(base)


def test_shrinkage_pulls_small_samples_harder() -> None:
    league = pd.Series([0.5, 0.5])
    made, att = pd.Series([8.0, 800.0]), pd.Series([10.0, 1000.0])
    out = ps.shrink(made, att, league, ps.BetaPrior(k=100))
    assert out[0] == pytest.approx((8 + 50) / 110)  # 0.8 raw -> ~0.53
    assert out[1] == pytest.approx((800 + 50) / 1100)  # 0.8 raw -> ~0.77
    assert ps.shrink(pd.Series([0.0]), pd.Series([0.0]), league[:1], ps.BetaPrior(100)).isna().all()


def test_rows_omit_missing_features_instead_of_zero() -> None:
    rows = ps.to_rows(ps.compute(frame(), train_through=2015))
    early = next(r for r in rows if r["season_id"] == 2012)
    assert "drives_100" not in early["raw"] and "drives_100" not in early["z"]
    assert "pts_100" in early["raw"]
