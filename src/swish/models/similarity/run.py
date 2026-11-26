"""Store each qualified player-season's nearest player-seasons (``swish ml similarity``).

Metric and evaluation come from research/reports/similarity_eval.json. The neighbour pool is
every qualified, full-tier player-season (any season, other players only), so a current player
can be compared with past ones; distances are in within-season z-scores, so eras are aligned.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.db.models.ml import Model, PlayerSimilarity
from swish.db.upsert import upsert
from swish.features.player_season import CLUSTER_FEATURES, VERSION
from swish.models.similarity import engine as e

NAME = "similarity"
TOP_K = 10


def load(session: Session) -> pd.DataFrame:
    rows = session.execute(
        text(
            "SELECT player_id, season_id, z FROM features.player_season_features "
            "WHERE feature_set_version = :v AND qualified AND tier = 'full' "
            "ORDER BY season_id, player_id"
        ),
        {"v": VERSION},
    ).all()
    ids = pd.DataFrame(
        [(r.player_id, r.season_id) for r in rows], columns=["player_id", "season_id"]
    )
    return pd.concat([ids, pd.DataFrame([r.z for r in rows])[list(CLUSTER_FEATURES)]], axis=1)


def run(session: Session, report_path: Path, code_version: str) -> tuple[int, int]:
    report: dict[str, Any] = json.loads(report_path.read_text())
    metric: e.Metric = report["chosen_metric"]
    df = load(session)
    space = e.Space.default()
    x = space.embed(df)
    players = df.player_id.to_numpy()
    model = Model(
        name=NAME,
        version=f"weighted_{metric}_v1",
        feature_set_version=VERSION,
        trained_through_season=int(df.season_id.max()),
        seed=0,
        params={
            "metric": metric,
            "top_k": TOP_K,
            "space": "within-season z-scores, group-weighted, no PCA",
            "pool": "qualified full-tier player-seasons, other players only",
            "features": list(CLUSTER_FEATURES),
        },
        metrics={k: v for k, v in report.items() if k in (metric, "test", "k", "k_utility")},
        code_version=code_version,
    )
    session.add(model)
    session.flush()
    rows: list[dict[str, Any]] = []
    for start in range(0, len(df), 500):  # chunked: the full distance matrix is ~4.7k^2
        q = x[start : start + 500]
        idx, dist = e.neighbours(q, players[start : start + 500], x, players, TOP_K, metric)
        for qi in range(len(q)):
            i = start + qi
            for rank, (j, d) in enumerate(zip(idx[qi], dist[qi], strict=True), start=1):
                rows.append(
                    {
                        "model_id": model.model_id,
                        "player_id": int(players[i]),
                        "season_id": int(df.season_id.iloc[i]),
                        "rank": rank,
                        "neighbor_player_id": int(players[j]),
                        "neighbor_season_id": int(df.season_id.iloc[j]),
                        "distance": round(float(d), 4),
                        "explanation": e.explain(space, x[i], x[j], df.iloc[i], df.iloc[int(j)]),
                    }
                )
    upsert(
        session, PlayerSimilarity.__table__, rows,
        ["model_id", "player_id", "season_id", "rank"],
        ["neighbor_player_id", "neighbor_season_id", "distance", "explanation"],
    )  # fmt: skip
    return model.model_id, len(rows)
