"""Archetype fit end to end against the test DB (synthetic features, not real players)."""

from __future__ import annotations

import json

import numpy as np
import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from swish.db.models.ml import ArchetypeDefinition, FeatureSet, Model, PlayerArchetype
from swish.db.models.ref import Source
from swish.features import player_season as ps
from swish.ingest.sources.nba_stats import players
from swish.models.archetypes.run import run

pytestmark = pytest.mark.db


def test_run_stores_model_definitions_and_soft_memberships(session: Session) -> None:
    sid = session.scalar(select(Source.source_id).where(Source.source_key == "nba_stats"))
    assert sid is not None
    rng = np.random.default_rng(3)
    for yr in (2021, 2022, 2024):
        session.execute(
            text(
                "INSERT INTO ref.seasons (season_id, label) VALUES (:s, :l) ON CONFLICT DO NOTHING"
            ),
            {"s": yr, "l": f"{yr}-{(yr + 1) % 100:02d}"},
        )
    recs = [
        players.PlayerRecord(str(9_100_000 + i), f"Synthetic {i}", 2020, 2025) for i in range(90)
    ]
    players.load(session, recs, sid, None)
    pids = [
        pid
        for (pid,) in session.execute(
            text(
                "SELECT player_id FROM ref.player_id_map "
                "WHERE provider_key LIKE '91000%' ORDER BY 1"
            )
        )
    ]
    session.add(
        FeatureSet(version=ps.VERSION, description="t", spec={}, params={}, code_version="t")
    )
    session.flush()
    centers = rng.normal(0, 4, size=(3, len(ps.CLUSTER_FEATURES)))
    for i, pid in enumerate(pids):
        for season in (2021, 2022, 2024):
            z = centers[i % 3] + rng.normal(0, 0.5, len(ps.CLUSTER_FEATURES))
            session.execute(
                text(
                    "INSERT INTO features.player_season_features (feature_set_version, player_id, "
                    "season_id, as_of_date, tier, qualified, minutes, raw, z) VALUES "
                    "(:v, :p, :s, '2025-04-13', 'full', true, 1500, '{}', CAST(:z AS jsonb))"
                ),
                {
                    "v": ps.VERSION, "p": pid, "s": season,
                    "z": json.dumps(dict(zip(ps.CLUSTER_FEATURES, map(float, z), strict=True))),
                },
            )  # fmt: skip
    fitted = run(session, k=3, train_through=2022, seed=7, code_version="test")
    model = session.get_one(Model, fitted.model_id)
    assert model.status == "candidate" and model.trained_through_season == 2022
    assert model.metrics["n_train"] == 180 and model.metrics["n_assigned"] == 270
    defs = session.scalars(
        select(ArchetypeDefinition).where(ArchetypeDefinition.model_id == model.model_id)
    ).all()
    assert len(defs) == 3 and all(d.label is None and d.exemplars for d in defs)
    memberships = session.execute(
        text(
            "SELECT player_id, season_id, sum(membership_prob) FROM ml.player_archetypes "
            "WHERE model_id = :m GROUP BY 1, 2"
        ),
        {"m": model.model_id},
    ).all()
    assert len(memberships) == 270  # held-out 2024 rows are assigned too
    assert all(float(total) == pytest.approx(1, abs=0.06) for _, _, total in memberships)
    assert (
        session.query(PlayerArchetype).filter(PlayerArchetype.membership_prob <= 0.05).count() == 0
    )
