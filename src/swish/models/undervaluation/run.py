"""Fit the conventional-value model on training seasons and store undervaluation scores for
every rated season (``swish ml undervaluation``)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.db.models.ml import Model, PlayerUndervaluation
from swish.db.upsert import upsert
from swish.features.player_season import VERSION
from swish.models.undervaluation import score as u

NAME = "undervaluation"
TRAIN_THROUGH = 2020  # t + 3 targets of the usefulness test stay inside validation


def run(session: Session, code_version: str) -> tuple[int, int]:
    rapm_id = session.execute(
        text(
            "SELECT model_id FROM ml.models WHERE name = 'rapm' AND status = 'production' "
            "ORDER BY model_id DESC LIMIT 1"
        )
    ).scalar_one()
    df = u.load(session, rapm_id)
    conv = u.Conventional().fit(df[df.season_id <= TRAIN_THROUGH])
    sc = u.score(df, conv)
    contrib = conv.contributions(df)
    assert conv.model is not None
    metrics = {
        "validation_t_plus_3": u.incremental_r2(sc, list(range(2013, TRAIN_THROUGH + 1))),
        "test_t_plus_3": u.incremental_r2(sc, [2021, 2022]),
        "coefficients": dict(zip(u.CONVENTIONAL, map(float, conv.model.coef_), strict=True)),
    }
    model = Model(
        name=NAME, version="ridge_conventional_v1", feature_set_version=VERSION,
        trained_through_season=TRAIN_THROUGH, seed=0,
        params={"conventional_features": list(u.CONVENTIONAL), "alpha": conv.alpha,
                "min_minutes": u.MIN_MINUTES, "value": "SWISH-RAPM net x possessions / 100",
                "rapm_model_id": rapm_id},
        metrics=metrics, code_version=code_version, status="candidate",
    )  # fmt: skip
    session.add(model)
    session.flush()
    sc["percentile"] = sc.groupby("season_id")["undervaluation"].rank(pct=True)
    rows: list[dict[str, Any]] = []
    cvals = contrib.to_numpy()
    names = list(contrib.columns)
    recs: list[dict[str, Any]] = sc.to_dict("records")  # type: ignore[assignment]
    for r, c in zip(recs, cvals, strict=True):
        top = sorted(zip(names, c, strict=True), key=lambda kv: -abs(kv[1]))[:3]
        rows.append(
            {
                "model_id": model.model_id, "player_id": int(r["player_id"]),
                "season_id": int(r["season_id"]), "value": round(float(r["value"]), 2),
                "conventional": round(float(r["conventional"]), 2),
                "undervaluation": round(float(r["undervaluation"]), 2),
                "percentile": round(float(r["percentile"]), 4),
                "drivers": [{"feature": k, "contribution": round(float(v), 1)} for k, v in top],
            }
        )  # fmt: skip
    upsert(
        session, PlayerUndervaluation.__table__, rows, ["model_id", "player_id", "season_id"],
        ["value", "conventional", "undervaluation", "percentile", "drivers"],
    )  # fmt: skip
    return model.model_id, len(rows)
