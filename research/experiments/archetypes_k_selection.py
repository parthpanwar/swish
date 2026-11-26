"""Archetype K selection: BIC and bootstrap stability over K (docs/05 §5.2).

Run: uv run python research/experiments/archetypes_k_selection.py --boot 100
Writes research/reports/archetypes_k_selection.json. Not imported by src/.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from swish.db.engine import session_factory
from swish.features.player_season import CLUSTER_FEATURES, VERSION
from swish.models.archetypes import fit

SEED = 20261126


def load(train_through: int) -> pd.DataFrame:
    with session_factory().begin() as s:
        rows = s.execute(
            text(
                "SELECT player_id, season_id, z FROM features.player_season_features "
                "WHERE feature_set_version = :v AND qualified AND tier = 'full' "
                "AND season_id <= :t ORDER BY season_id, player_id"
            ),
            {"v": VERSION, "t": train_through},
        ).all()
    z = pd.DataFrame([r.z for r in rows])[list(CLUSTER_FEATURES)]
    ids = pd.DataFrame(
        [(r.player_id, r.season_id) for r in rows], columns=["player_id", "season_id"]
    )
    return pd.concat([ids, z], axis=1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=100)
    ap.add_argument("--kmin", type=int, default=6)
    ap.add_argument("--kmax", type=int, default=20)
    ap.add_argument("--train-through", type=int, default=2023)
    ap.add_argument("--out", default="research/reports/archetypes_k_selection.json")
    a = ap.parse_args()
    df = load(a.train_through)
    z = df[list(CLUSTER_FEATURES)]
    assert not z.isna().any().any(), "full-tier qualified rows must have every cluster feature"
    space = fit.fit_space(z, seed=SEED)
    x = space.transform(z)
    t0 = time.time()
    results = fit.evaluate_k(x, range(a.kmin, a.kmax + 1), a.boot, SEED)
    chosen, rule = fit.choose_k(results)
    report = {
        "n_train": len(df),
        "seasons": [int(df.season_id.min()), int(df.season_id.max())],
        "pca_components": int(space.pca.n_components_),
        "pca_variance": round(float(space.pca.explained_variance_ratio_.sum()), 4),
        "bootstraps": a.boot,
        "seed": SEED,
        "results": fit.summarize(results),
        "chosen_k": chosen.k,
        "rule": rule,
        "seconds": round(time.time() - t0, 1),
    }
    out = Path(a.out)
    out.write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "results"}, indent=2))
    print(pd.DataFrame(report["results"]).to_string(index=False))


if __name__ == "__main__":
    main()
