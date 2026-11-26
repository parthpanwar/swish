"""Apply reviewed or proposed archetype labels from ``labels_<model_version>.yaml``."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from swish.db.models.ml import ArchetypeDefinition, Model

HERE = Path(__file__).parent


def signature(centroid: dict[str, float], n: int = 3) -> list[str]:
    top = sorted(centroid.items(), key=lambda kv: -abs(kv[1]))[:n]
    return [("+" if v >= 0 else "-") + f for f, v in top]


def apply(session: Session, model_id: int, path: Path | None = None) -> list[str]:
    """Write labels to ml.archetype_definitions. Returns problems (signature mismatches)."""
    model = session.get_one(Model, model_id)
    path = path or HERE / f"labels_{model.version}.yaml"
    doc: dict[str, Any] = yaml.safe_load(path.read_text())
    if doc.get("model_version") != model.version:
        return [f"{path.name} is for {doc.get('model_version')}, model is {model.version}"]
    defs = {
        d.archetype_id: d
        for d in session.scalars(
            select(ArchetypeDefinition).where(ArchetypeDefinition.model_id == model_id)
        )
    }
    problems = []
    for item in doc["labels"]:
        d = defs.get(int(item["archetype_id"]))
        if d is None:
            problems.append(f"archetype {item['archetype_id']} not in model {model_id}")
            continue
        sig = signature(d.centroid)
        if sig != list(item["signature"]):
            problems.append(f"archetype {d.archetype_id}: signature {sig} != {item['signature']}")
            continue
        d.label = str(item["label"])
        d.justification = " ".join(str(item["justification"]).split())
        d.label_status = str(item.get("status", "proposed"))
    return problems
