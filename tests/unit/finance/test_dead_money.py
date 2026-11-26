"""Tests for curated dead money and cap holds."""

from pathlib import Path

from swish.ingest.sources.curated import dead_money
from swish.ingest.sources.curated.common import blocking

REPO = Path(__file__).resolve().parents[3]


def test_repo_dead_money_file_is_valid() -> None:
    path = REPO / "data/curated/cba/dead_money.yaml"
    rows, issues = dead_money.parse(path)
    assert blocking(issues) == []
    assert len(rows) >= 0


def test_dead_money_rejects_invalid_kind(tmp_path: Path) -> None:
    bad_yaml = """
dead_money:
  - team: BOS
    nba_person_id: 12345
    season_id: 2026
    kind: invalid_kind
    amount_usd: 1000000
    source_url: https://hoopsrumors.com/test
"""
    p = tmp_path / "dm.yaml"
    p.write_text(bad_yaml)
    _rows, issues = dead_money.parse(p)
    assert len(blocking(issues)) > 0
    assert any("kind must be one of" in i.message for i in issues)


def test_dead_money_rejects_negative_amount(tmp_path: Path) -> None:
    bad_yaml = """
dead_money:
  - team: BOS
    nba_person_id: 12345
    season_id: 2026
    kind: stretched
    amount_usd: -500
    source_url: https://hoopsrumors.com/test
"""
    p = tmp_path / "dm.yaml"
    p.write_text(bad_yaml)
    _rows, issues = dead_money.parse(p)
    assert len(blocking(issues)) > 0
    assert any("non-negative" in i.message for i in issues)
