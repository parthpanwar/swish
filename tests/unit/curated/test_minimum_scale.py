from pathlib import Path

from swish.ingest.sources.curated import minimum_scale
from swish.ingest.sources.curated.common import blocking


def test_minimum_scale_rejects_missing_url(tmp_path: Path) -> None:
    p = tmp_path / "min.yaml"
    p.write_text(
        "verified_on: 2026-11-26\n"
        "seasons:\n"
        "  2026:\n"
        "    source: not-a-url\n"
        "    scale:\n" + "\n".join(f"      {y}: {1000000 + y * 100000}" for y in range(11)) + "\n"
    )
    _rows, issues = minimum_scale.parse(p)
    assert any("needs a source URL" in i.message for i in blocking(issues))


def test_minimum_scale_rejects_incomplete_scale(tmp_path: Path) -> None:
    p = tmp_path / "min.yaml"
    p.write_text(
        "verified_on: 2026-11-26\n"
        "seasons:\n"
        "  2026:\n"
        "    source: https://example.com/min\n"
        "    scale:\n"
        "      0: 1000000\n"
        "      1: 1500000\n"
    )
    _rows, issues = minimum_scale.parse(p)
    assert any("needs exactly years of service 0-10" in i.message for i in blocking(issues))
