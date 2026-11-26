"""Run and store a season simulation (``swish sim season``)."""

from __future__ import annotations

import numpy as np
from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.db.models.sim import SeasonRun, TeamOutcome
from swish.models.team_strength import season as ss
from swish.models.valuation import basis as b

PICK_DRAFTS = (2012, 2021)


def pick_values(session: Session, rapm_model_id: int, replacement_net: float) -> np.ndarray:
    """Fitted 4-season PAR for slots 1..30 (the value-by-slot curve)."""
    out = b.pick_outcomes(
        b.drafted(session, *PICK_DRAFTS), b.ratings(session, rapm_model_id), replacement_net
    )
    curve = b.slot_curve(out)
    vals: np.ndarray = curve["fitted_par4"].to_numpy()[:30]
    return vals


def run(
    session: Session, season: int, iters: int, seed: int, code_version: str
) -> tuple[int, ss.League]:
    rapm_id = int(
        session.execute(
            text(
                "SELECT model_id FROM ml.models WHERE name = 'rapm' AND status = 'production'"
                " ORDER BY model_id DESC LIMIT 1"
            )
        ).scalar_one()
    )
    rep = b.replacement_level(session, rapm_id, season)
    lg = ss.build_league(session, season, rapm_id, rep.net)
    res = ss.simulate(lg, iters, seed)
    vals = pick_values(session, rapm_id, rep.net)
    run_row = SeasonRun(
        season_id=season, iterations=iters, seed=seed, rapm_model_id=rapm_id,
        lottery_rules="data/curated/draft/lottery_2027.yaml", notes=res["notes"],
        code_version=code_version,
    )  # fmt: skip
    session.add(run_row)
    session.flush()
    for t in res["teams"]:
        dist = np.array(t["pick_dist"])
        order = np.argsort(vals)
        cdf = np.cumsum(dist[order])
        i10 = int(np.searchsorted(cdf, 0.1))
        i90 = min(int(np.searchsorted(cdf, 0.9)), 29)
        session.add(
            TeamOutcome(
                run_id=run_row.run_id, franchise_id=t["franchise_id"],
                strength_mean=t["strength_mean"], strength_sd=t["strength_sd"],
                wins_mean=t["wins_mean"], wins_p10=t["wins_p10"], wins_p90=t["wins_p90"],
                p_playoffs=t["p_playoffs"], p_finals=t["p_finals"], p_title=t["p_title"],
                pick_dist=t["pick_dist"],
                pick_value={
                    "expected_par4": round(float(dist @ vals), 1),
                    "p10_par4": round(float(vals[order][i10]), 1),
                    "p90_par4": round(float(vals[order][i90]), 1),
                    "expected_slot": round(float(dist @ np.arange(1, 31)), 1),
                },
            )
        )  # fmt: skip
    return run_row.run_id, lg
