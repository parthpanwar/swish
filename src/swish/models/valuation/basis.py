"""Replacement level, points above replacement and the draft-pick value-by-slot curve.

Units: **points above replacement (PAR)** = (SWISH-RAPM net - replacement net) x possessions
/ 100. That's impact points versus a freely available player. SWISH doesn't convert to wins
yet: a points-per-win constant would need its own derivation (from team results), and isn't
assumed.

- **Replacement level (§5.6.1):** the possession-weighted mean RAPM net of the players the
  market prices as freely available: 2026-27 contracts estimated at the minimum scale, plus
  two-way players on the latest roster snapshot. It uses their most recent rated season.
- **Value by slot (§5.6.6):** for each pick 1-60 in the drafts whose first four seasons are all
  rated, the PAR summed over those four seasons. Seasons with no rating count as 0 (the minutes
  went to a replacement player). The curve is a decreasing isotonic fit, plus quantiles by
  slot band, because pick value is a distribution.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sqlalchemy import text
from sqlalchemy.orm import Session

FIRST_YEARS = 4
BANDS = ((1, 3), (4, 10), (11, 20), (21, 30), (31, 45), (46, 60))

REPLACEMENT_SQL = """
WITH cheap AS (
    SELECT pc.player_id FROM finance.salary_estimates e
    JOIN finance.contract_years cy USING (contract_year_id)
    JOIN finance.player_contracts pc USING (contract_id)
    WHERE cy.season_id = :contract_season AND e.method = 'minimum_scale'
    UNION
    SELECT player_id FROM assets.roster_snapshots
    WHERE roster_status = 'two_way' AND as_of = (SELECT max(as_of) FROM assets.roster_snapshots)
), latest AS (
    SELECT DISTINCT ON (r.player_id) r.player_id, r.net::float AS net, r.possessions::float AS poss
    FROM ml.player_ratings r JOIN cheap USING (player_id)
    WHERE r.model_id = :m AND r.possessions > 0
    ORDER BY r.player_id, r.season_id DESC
)
SELECT net, poss FROM latest
"""


@dataclass(frozen=True)
class Replacement:
    net: float
    players: int
    se: float


def replacement_level(session: Session, rapm_model_id: int, contract_season: int) -> Replacement:
    rows = session.execute(
        text(REPLACEMENT_SQL), {"m": rapm_model_id, "contract_season": contract_season}
    ).all()
    net = np.array([r[0] for r in rows], dtype=float)
    w = np.array([r[1] for r in rows], dtype=float)
    mean = float(np.average(net, weights=w))
    # effective-sample standard error of a weighted mean
    n_eff = w.sum() ** 2 / (w**2).sum()
    sd = float(np.sqrt(np.average((net - mean) ** 2, weights=w)))
    return Replacement(mean, len(rows), sd / float(np.sqrt(n_eff)))


def ratings(session: Session, rapm_model_id: int) -> pd.DataFrame:
    rows = session.execute(
        text(
            "SELECT player_id, season_id, net::float AS net, possessions::float AS poss"
            " FROM ml.player_ratings WHERE model_id = :m"
        ),
        {"m": rapm_model_id},
    ).mappings()
    return pd.DataFrame([dict(r) for r in rows])


def par(r: pd.DataFrame, replacement_net: float) -> pd.Series:
    out: pd.Series = (r["net"] - replacement_net) * r["poss"] / 100.0
    return out


def drafted(session: Session, first: int, last: int) -> pd.DataFrame:
    rows = session.execute(
        text(
            "SELECT player_id, full_name AS name, draft_year, draft_number FROM ref.players"
            " WHERE draft_year BETWEEN :a AND :b AND draft_number BETWEEN 1 AND 60"
        ),
        {"a": first, "b": last},
    ).mappings()
    return pd.DataFrame([dict(r) for r in rows])


def pick_outcomes(draft: pd.DataFrame, r: pd.DataFrame, replacement_net: float) -> pd.DataFrame:
    """PAR over each pick's first FIRST_YEARS seasons (season_id = draft_year .. +3)."""
    v = r.assign(par=par(r, replacement_net))[["player_id", "season_id", "par"]]
    m = draft.merge(v, on="player_id", how="left")
    m = m[m["season_id"].isna() | m["season_id"].between(m["draft_year"], m["draft_year"] + 3)]
    total = m.groupby(["player_id"])["par"].sum(min_count=0).fillna(0.0)
    out = draft.set_index("player_id").assign(par4=total).reset_index()
    out["par4"] = out["par4"].fillna(0.0)
    return out


def slot_curve(outcomes: pd.DataFrame) -> pd.DataFrame:
    x = outcomes["draft_number"].to_numpy(dtype=float)
    y = outcomes["par4"].to_numpy(dtype=float)
    iso = IsotonicRegression(increasing=False).fit(x, y)
    slots = np.arange(1, 61, dtype=float)
    raw = outcomes.groupby("draft_number")["par4"].agg(["mean", "count"]).reindex(range(1, 61))
    return pd.DataFrame(
        {"slot": slots.astype(int), "fitted_par4": iso.predict(slots),
         "raw_mean": raw["mean"].to_numpy(), "n": raw["count"].fillna(0).to_numpy()}
    )  # fmt: skip


def band_quantiles(outcomes: pd.DataFrame) -> list[dict[str, float | int | str]]:
    out: list[dict[str, float | int | str]] = []
    for a, b in BANDS:
        y = outcomes.loc[outcomes["draft_number"].between(a, b), "par4"].to_numpy(dtype=float)
        q = np.quantile(y, [0.1, 0.5, 0.9])
        out.append({
            "slots": f"{a}-{b}", "n": len(y), "mean": round(float(y.mean()), 1),
            "p10": round(float(q[0]), 1), "p50": round(float(q[1]), 1),
            "p90": round(float(q[2]), 1),
            "share_positive": round(float((y > 0).mean()), 3),
        })  # fmt: skip
    return out
