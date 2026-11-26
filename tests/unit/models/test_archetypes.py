"""Archetype pipeline on synthetic clusters (no real data)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from swish.features.player_season import CLUSTER_FEATURES
from swish.models.archetypes import fit, labels


def blobs(k: int = 4, n: int = 120, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    centers = rng.normal(0, 4, size=(k, len(CLUSTER_FEATURES)))
    x = np.vstack([c + rng.normal(0, 0.6, size=(n, len(CLUSTER_FEATURES))) for c in centers])
    return pd.DataFrame(x, columns=list(CLUSTER_FEATURES))


def test_group_weights_equalise_groups() -> None:
    w = fit.group_weights(CLUSTER_FEATURES)
    groups: dict[str, float] = {}
    from swish.features.player_season import BY_NAME

    for f, wi in zip(CLUSTER_FEATURES, w, strict=True):
        groups[BY_NAME[f].group] = groups.get(BY_NAME[f].group, 0) + wi**2
    assert all(v == pytest.approx(1.0) for v in groups.values())  # equal variance per group


def test_selection_finds_true_k_on_separated_clusters() -> None:
    z = blobs(k=4)
    space = fit.fit_space(z, seed=1)
    x = space.transform(z)
    results = fit.evaluate_k(x, [3, 4, 5, 6], n_boot=8, seed=1)
    chosen, rule = fit.choose_k(results)
    assert chosen.k == 4 and "lowest BIC" in rule
    assert next(r for r in results if r.k == 4).ari_median > 0.9


def test_choose_k_reports_failure_when_nothing_is_stable() -> None:
    r = [fit.KResult(k, 100.0 - k, 0.3 + k / 100, 0.2, 0.1, 2.0, 0.1) for k in (6, 7, 8)]
    chosen, rule = fit.choose_k(r)
    assert chosen.k == 8 and rule.startswith("NO K")


def test_temporal_stability_separates_real_change_from_noise() -> None:
    meta = pd.DataFrame({"player_id": [1, 1, 2, 2], "season_id": [2015, 2016, 2015, 2016]})
    main = np.array([0, 0, 1, 2])  # player 2 changes archetype ...
    x = np.array([[0.0], [0.1], [0.0], [5.0]])  # ... and their features moved a lot
    ts = fit.temporal_stability(meta, main, x)
    assert ts.pairs == 2 and ts.kept_main == 0.5
    assert ts.kept_when_features_stable == 1.0 and ts.kept_when_features_moved == 0.0


def test_label_signature_guards_against_permuted_clusters() -> None:
    assert labels.signature({"a": 0.2, "b": -1.5, "c": 0.9, "d": 0.1}) == ["-b", "+c", "+a"]


def test_shipped_label_file_covers_every_archetype_once() -> None:
    import yaml

    doc = yaml.safe_load((labels.HERE / "labels_gmm_full_k7_v1.yaml").read_text())
    ids = [item["archetype_id"] for item in doc["labels"]]
    assert sorted(ids) == list(range(7))
    assert all(item["justification"] and len(item["signature"]) == 3 for item in doc["labels"])
