from __future__ import annotations

from pathlib import Path

import pytest

from swish.ingest.policy import SourcePolicy


@pytest.fixture
def approved_policy() -> SourcePolicy:
    return SourcePolicy(
        source_key="nba_stats",
        status="approved",
        allowed_to_cache_raw=True,
        min_interval_seconds=2.5,
        jitter_seconds=0.0,
    )


@pytest.fixture
def raw_root(tmp_path: Path) -> Path:
    return tmp_path / "raw"
