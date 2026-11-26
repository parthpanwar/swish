"""Pick-movement parser on synthetic entries."""

from __future__ import annotations

from pathlib import Path

from swish.ingest.sources.curated import picks
from swish.ingest.sources.curated.common import blocking

DOC = """
trades:
  - date: 2026-02-05
    teams: [AAA, BBB]
    source_url: https://example.org/t
    picks:
      - {to: AAA, from: BBB, year: 2027, round: 1, description: "2027 first-round pick"}
      - {to: AAA, round: 2, description: "Future second-round pick"}
      - {to: AAA, from: BBB, round: 2, original: BBB, description: "x"}
      - {to: AAA, from: BBB, year: 2025, round: 2, description: "old pick"}
  - date: 2026-02-05
    teams: [AAA, BBB, CCC]
    source_url: https://example.org/t
    picks:
      - {to: CCC, year: 2030, round: 1, original: DDD, quantity: 1, description: "(via D)"}
"""


def test_parse(tmp_path: Path) -> None:
    p = tmp_path / "m.yaml"
    p.write_text(DOC)
    rows, issues = picks.parse(p)
    assert [r.description for r in rows] == ["2027 first-round pick", "(via D)"]
    assert rows[1].from_team is None and rows[1].original_team == "DDD"
    assert (
        len(blocking(issues)) == 3
    )  # unknown sender in 2-team trade, original a party, past draft
