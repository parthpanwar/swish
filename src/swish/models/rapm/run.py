"""Fit and store SWISH-RAPM ratings for every season window (``swish ml rapm``).

Hyperparameters and evaluation metrics come from the evaluation report
(research/reports/rapm_eval.json), so the stored model records what was tested.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from swish.db.models.ml import Model, PlayerRating
from swish.db.upsert import upsert
from swish.features.player_season import VERSION
from swish.models.rapm import fit as r
from swish.models.rapm import pipeline as pl
from swish.models.rapm import prior as pr

NAME = "rapm"


def run(session: Session, report_path: Path, last: int, code_version: str) -> tuple[int, int]:
    report: dict[str, Any] = json.loads(report_path.read_text())
    best = report["best_swish"]
    lam, decay, alpha = float(best["lam"]), float(best["decay"]), float(best["alpha"])
    st = r.load_stints(session, 2010, last)
    box = pr.load_box(session, 2010, last)
    first = pl.first_swish_season(st)
    targets = pl.TargetCache(float(report["best_plain"]["lam"]), decay)
    model = Model(
        name=NAME,
        version="swish_rapm_v1",
        feature_set_version=VERSION,
        trained_through_season=last,
        seed=0,
        params={
            "lam": lam,
            "alpha": alpha,
            "decay": decay,
            "years": pl.YEARS,
            "prior_target_lam": report["best_plain"]["lam"],
            "prior_features": list(pr.PRIOR_FEATURES),
            "stints": "regular season, quality_flag ok, possessions > 0",
            "windows": f"one per season {first}..{last}, each using seasons <= that season",
        },
        metrics={
            "validation_mean_rmse": report["validation_mean"],
            "test_mean_rmse": report["test_mean"],
            "test": report["test"],
            "report": str(report_path),
        },
        code_version=code_version,
    )
    session.add(model)
    session.flush()
    n = 0
    for t in range(first, last + 1):
        rt = pl.swish(st, box, t, lam, decay, alpha, targets, with_se=True)
        poss = pr.player_possessions(st, t)
        assert rt.se_o is not None and rt.se_d is not None
        rows = [
            {
                "model_id": model.model_id,
                "player_id": int(pid),
                "season_id": t,
                "o": round(float(o), 3),
                "d": round(float(d), 3),
                "net": round(float(o + d), 3),
                "se_o": round(float(so), 3),
                "se_d": round(float(sd), 3),
                "possessions": round(poss[pid], 1),
            }
            for pid, o, d, so, sd in zip(rt.players, rt.o, rt.d, rt.se_o, rt.se_d, strict=True)
            if poss.get(pid, 0) > 0  # rate players who played that season
        ]
        upsert(
            session, PlayerRating.__table__, rows, ["model_id", "player_id", "season_id"],
            ["o", "d", "net", "se_o", "se_d", "possessions"],
        )  # fmt: skip
        n += len(rows)
    return model.model_id, n
