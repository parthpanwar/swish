"""Market value curve and contract surplus (docs/05-ml-research-plan.md §5.6.3).

**Market curve:** first-year salary as a share of that season's cap, against the player's
expected points above replacement (PAR) when the contract started: his latest RAPM net (rate)
x his average possessions over his last three rated seasons (availability), so one injured
season doesn't zero a player out. It's
fitted on **open-market** deals only: veteran contracts and offer sheets, excluding minimum
signings, rookie scale, extensions and two-way deals. The fit is increasing isotonic
regression, so the max-contract ceiling shows up as a flat top rather than being extrapolated
through.

**Surplus** for a contract season = market value of the player's PAR (curve share x that
season's cap) - his salary that season (the assumption-layer estimate). v1 holds PAR at its
latest level for every remaining season, with no aging. It's computed only for seasons with a
curated cap (2023-24 → 2026-27).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.models.valuation.expected import ExpectedPar

SIGNINGS_SQL = """
WITH first_year AS (
    SELECT DISTINCT ON (cy.contract_id) cy.contract_id, cy.season_id, e.estimate_usd, e.method
    FROM finance.contract_years cy JOIN finance.salary_estimates e USING (contract_year_id)
    ORDER BY cy.contract_id, cy.season_id
)
SELECT pc.contract_id, pc.player_id, p.full_name AS name, pc.signed_via,
       fy.season_id AS first_season,
       fy.estimate_usd::float AS salary, fy.method, cap.value_usd::float AS cap,
       r.season_id AS rated_season, r.net::float AS net, r.possessions::float AS poss
FROM finance.player_contracts pc
JOIN ref.players p USING (player_id)
JOIN first_year fy USING (contract_id)
JOIN finance.cba_parameters cap ON cap.season_id = fy.season_id AND cap.parameter = 'salary_cap'
JOIN LATERAL (
    SELECT max(season_id) AS season_id,
           (array_agg(net ORDER BY season_id DESC))[1] AS net,
           avg(possessions) AS possessions
    FROM (SELECT season_id, net, possessions FROM ml.player_ratings
          WHERE model_id = :m AND player_id = pc.player_id AND season_id < fy.season_id
          ORDER BY season_id DESC LIMIT 3) last3
    HAVING count(*) > 0
) r ON true
WHERE pc.contract_type IN ('veteran', 'rfa_offer_sheet') AND pc.signed_via <> 'minimum'
  AND fy.method <> 'two_way_excluded'
"""

SEASONS_SQL = """
SELECT pc.contract_id, pc.player_id, p.full_name AS name, cy.season_id,
       e.estimate_usd::float AS salary, e.low_usd::float AS salary_low,
       e.high_usd::float AS salary_high, e.method, cap.value_usd::float AS cap
FROM finance.player_contracts pc
JOIN ref.players p USING (player_id)
JOIN finance.contract_years cy USING (contract_id)
JOIN finance.salary_estimates e USING (contract_year_id)
JOIN finance.cba_parameters cap ON cap.season_id = cy.season_id AND cap.parameter = 'salary_cap'
WHERE cy.season_id >= :from_season AND e.method <> 'two_way_excluded'
"""

LATEST_SQL = """
SELECT player_id, max(season_id) AS rated_season,
       (array_agg(net::float ORDER BY season_id DESC))[1] AS net, avg(possessions)::float AS poss
FROM (SELECT player_id, season_id, net, possessions,
             row_number() OVER (PARTITION BY player_id ORDER BY season_id DESC) AS k
      FROM ml.player_ratings WHERE model_id = :m) r
WHERE k <= 3 GROUP BY player_id
"""


AGES_SQL = """
SELECT player_id, season_id AS rated_season, age::float AS age FROM stats.player_season_stats
WHERE franchise_id IS NULL AND season_type = 'regular'
"""


def _par(
    session: Session, df: pd.DataFrame, replacement_net: float, expected: ExpectedPar | None
) -> pd.Series:
    """Raw PAR (rate x availability), or the age-aware expected PAR when a model is given."""
    raw = (df["net"] - replacement_net) * df["poss"] / 100.0
    if expected is None:
        return raw
    ages = pd.DataFrame([dict(r) for r in session.execute(text(AGES_SQL)).mappings()])
    age = df[["player_id", "rated_season"]].merge(ages, how="left")["age"].fillna(27.0)
    vals = [
        expected.predict_one(float(r), float(a)) if pd.notna(r) else np.nan
        for r, a in zip(raw.to_numpy(), age.to_numpy(), strict=True)
    ]
    return pd.Series(vals, index=df.index)


def signings(
    session: Session,
    rapm_model_id: int,
    replacement_net: float,
    expected: ExpectedPar | None = None,
) -> pd.DataFrame:
    rows = session.execute(text(SIGNINGS_SQL), {"m": rapm_model_id}).mappings()
    df = pd.DataFrame([dict(r) for r in rows])
    df["cap_share"] = df["salary"] / df["cap"]
    df["par"] = _par(session, df, replacement_net, expected)
    return df


@dataclass
class MarketCurve:
    model: IsotonicRegression | None = None
    n: int = 0

    def fit(self, par: np.ndarray, share: np.ndarray) -> MarketCurve:
        self.model = IsotonicRegression(increasing=True, out_of_bounds="clip").fit(par, share)
        self.n = len(par)
        return self

    def share(self, par: np.ndarray) -> np.ndarray:
        assert self.model is not None
        out: np.ndarray = self.model.predict(par)
        return out


def cross_validated_mae(df: pd.DataFrame, folds: int = 5, seed: int = 0) -> dict[str, float]:
    """Out-of-fold MAE of predicted cap share vs a flat (mean share) baseline."""
    rng = np.random.default_rng(seed)
    fold = rng.integers(0, folds, len(df))
    pred = np.empty(len(df))
    flat = np.empty(len(df))
    x, y = df["par"].to_numpy(dtype=float), df["cap_share"].to_numpy(dtype=float)
    for k in range(folds):
        tr, te = fold != k, fold == k
        pred[te] = MarketCurve().fit(x[tr], y[tr]).share(x[te])
        flat[te] = y[tr].mean()
    return {
        "mae_curve": round(float(np.abs(pred - y).mean()), 4),
        "mae_flat": round(float(np.abs(flat - y).mean()), 4),
        "spearman": round(float(pd.Series(x).corr(pd.Series(y), method="spearman")), 3),
    }


def surplus(
    session: Session,
    curve: MarketCurve,
    rapm_model_id: int,
    replacement_net: float,
    from_season: int,
    expected: ExpectedPar | None = None,
) -> pd.DataFrame:
    seasons = pd.DataFrame(
        [
            dict(r)
            for r in session.execute(text(SEASONS_SQL), {"from_season": from_season}).mappings()
        ]
    )
    latest = pd.DataFrame(
        [dict(r) for r in session.execute(text(LATEST_SQL), {"m": rapm_model_id}).mappings()]
    )
    df = seasons.merge(latest, on="player_id", how="left")
    df["par"] = _par(session, df, replacement_net, expected)
    rated = df["par"].notna()
    df["market_value"] = np.nan
    df.loc[rated, "market_value"] = (
        curve.share(df.loc[rated, "par"].to_numpy()) * df.loc[rated, "cap"]
    )
    df["surplus"] = df["market_value"] - df["salary"]
    df["surplus_low"] = df["market_value"] - df["salary_high"]
    df["surplus_high"] = df["market_value"] - df["salary_low"]
    return df


def values_now_future(session: Session, rapm_model_id: int, season: int) -> pd.DataFrame:
    """Per player under contract in ``season``: surplus now and surplus two seasons out.

    Future surplus = market value of expected PAR at age + 2, minus this season's salary, both
    in this season's cap dollars (future caps aren't curated). It's a labelled simplification
    used for team-specific trade weights, not a forecast of future contracts.
    """
    from swish.models.valuation import basis as b
    from swish.models.valuation import expected as ex

    rep = b.replacement_level(session, rapm_model_id, season)
    fr = ex.frame(session, rapm_model_id, rep.net)
    model = ex.ExpectedPar.fit(fr[fr.season_id <= season - 3])
    sg = signings(session, rapm_model_id, rep.net, model)
    curve = MarketCurve().fit(sg["par"].to_numpy(), sg["cap_share"].to_numpy())
    df = surplus(session, curve, rapm_model_id, rep.net, season, model)
    df = df[(df.season_id == season) & df["par"].notna()].copy()
    ages = pd.DataFrame([dict(r) for r in session.execute(text(AGES_SQL)).mappings()])
    age = df[["player_id", "rated_season"]].merge(ages, how="left")["age"].fillna(27.0)
    raw = (df["net"] - rep.net) * df["poss"] / 100.0
    # two seasons out: chain the model (expected PAR over the next two seasons becomes the
    # starting level, then project again from age + 2), so young players develop and older
    # players decline
    par_future = np.array([
        model.predict_one(model.predict_one(float(r), float(a)), float(a) + 2)
        for r, a in zip(raw.to_numpy(), age.to_numpy(), strict=True)
    ])  # fmt: skip
    df["surplus_future"] = curve.share(par_future) * df["cap"].to_numpy() - df["salary"].to_numpy()
    return df[["player_id", "surplus", "surplus_future"]].drop_duplicates("player_id")
