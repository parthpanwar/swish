"""Fit the market curve and store contract surplus (``swish ml surplus``)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import delete, text
from sqlalchemy.orm import Session

from swish.db.models.ml import ContractSurplus, Model
from swish.db.upsert import upsert
from swish.features.player_season import VERSION
from swish.models.valuation import basis as b
from swish.models.valuation import expected as ex
from swish.models.valuation import market as mk

NAME = "contract_surplus"


def run(
    session: Session, code_version: str, contract_season: int, from_season: int
) -> tuple[int, int]:
    rapm_id = session.execute(
        text(
            "SELECT model_id FROM ml.models WHERE name = 'rapm' AND status = 'production' "
            "ORDER BY model_id DESC LIMIT 1"
        )
    ).scalar_one()
    rep = b.replacement_level(session, rapm_id, contract_season)
    fr = ex.frame(session, rapm_id, rep.net)
    expected = ex.ExpectedPar.fit(fr[fr.season_id <= contract_season - 3])  # outcomes known
    sg = mk.signings(session, rapm_id, rep.net, expected)
    curve = mk.MarketCurve().fit(sg["par"].to_numpy(), sg["cap_share"].to_numpy())
    sp = mk.surplus(session, curve, rapm_id, rep.net, from_season, expected).dropna(
        subset=["surplus"]
    )
    model = Model(
        name=NAME, version="isotonic_open_market_v2_expected_par", feature_set_version=VERSION,
        trained_through_season=contract_season, seed=0,
        params={"rapm_model_id": rapm_id, "replacement_net": round(rep.net, 3),
                "replacement_players": rep.players, "signings": len(sg),
                "par": "expected PAR over the next two seasons: OLS on raw PAR (latest net x "
                       "mean possessions of last 3 seasons) and age (models/valuation/expected.py)",
                "expected_par_coef": [round(float(c), 4) for c in expected.coef]},
        metrics={"cv": mk.cross_validated_mae(sg)}, code_version=code_version, status="candidate",
    )  # fmt: skip
    session.add(model)
    session.flush()
    session.execute(delete(ContractSurplus).where(ContractSurplus.model_id == model.model_id))
    recs: list[dict[str, Any]] = sp.to_dict("records")  # type: ignore[assignment]
    rows = [
        {
            "model_id": model.model_id, "contract_id": int(r["contract_id"]),
            "season_id": int(r["season_id"]), "player_id": int(r["player_id"]),
            "par": round(float(r["par"]), 1), "market_value_usd": round(float(r["market_value"])),
            "salary_usd": round(float(r["salary"])), "surplus_usd": round(float(r["surplus"])),
            "surplus_low_usd": round(float(r["surplus_low"])),
            "surplus_high_usd": round(float(r["surplus_high"])),
        }
        for r in recs
    ]  # fmt: skip
    upsert(
        session, ContractSurplus.__table__, rows, ["model_id", "contract_id", "season_id"],
        ["player_id", "par", "market_value_usd", "salary_usd", "surplus_usd", "surplus_low_usd",
         "surplus_high_usd"],
    )  # fmt: skip
    return model.model_id, len(rows)
