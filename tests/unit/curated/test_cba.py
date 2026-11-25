from pathlib import Path

from swish.ingest.sources.curated import cba
from swish.ingest.sources.curated.common import blocking

REPO = Path(__file__).resolve().parents[3]


def test_repo_parameters_file_is_valid_and_fully_cited() -> None:
    records, issues = cba.parse(REPO / "data/curated/cba/parameters.yaml")
    assert blocking(issues) == []
    assert {r.season_id for r in records} == {2023, 2024, 2025, 2026}
    assert len(records) == 4 * 9
    assert all(r.source_url.startswith("https://") for r in records)


def write(tmp_path: Path, body: str) -> Path:
    p = tmp_path / "p.yaml"
    p.write_text("verified_on: 2026-11-26\nseasons:\n" + body)
    return p


def test_missing_source_is_blocking(tmp_path: Path) -> None:
    _, issues = cba.parse(
        write(tmp_path, "  2025:\n    cba_version: x\n    salary_cap: {value: 1, kind: official}\n")
    )
    assert any("source" in i.message for i in blocking(issues))


def test_ordering_violation_is_blocking(tmp_path: Path) -> None:
    body = (
        "  2025:\n    cba_version: x\n"
        "    salary_cap: {value: 200, source: https://e.x, kind: official}\n"
        "    tax_level: {value: 100, source: https://e.x, kind: official}\n"
    )
    _, issues = cba.parse(write(tmp_path, body))
    assert any("salary_cap < tax_level" in i.message for i in blocking(issues))


def test_cap_jump_over_ten_percent_is_flagged(tmp_path: Path) -> None:
    cap = "    salary_cap: {{value: {v}, source: https://e.x, kind: official}}\n"
    body = (
        "  2024:\n    cba_version: x\n"
        + cap.format(v=100)
        + "  2025:\n    cba_version: x\n"
        + cap.format(v=125)
    )
    _, issues = cba.parse(write(tmp_path, body))
    assert [i.severity for i in issues] == ["flag"]


def test_unknown_parameter_and_bad_value(tmp_path: Path) -> None:
    body = (
        "  2025:\n    cba_version: x\n"
        "    luxury_vibes: {value: 1, source: https://e.x, kind: official}\n"
        "    salary_cap: {value: 1.5, source: https://e.x, kind: official}\n"
    )
    _, issues = cba.parse(write(tmp_path, body))
    assert len(blocking(issues)) == 2


def test_maximum_ten_percent_rise_with_rounding_is_not_flagged(tmp_path: Path) -> None:
    # 2024-25 -> 2025-26: $140.588M -> $154.647M, the maximum 10% after rounding.
    cap = "    salary_cap: {{value: {v}, source: https://e.x, kind: official}}\n"
    body = (
        "  2024:\n    cba_version: x\n"
        + cap.format(v=140588000)
        + "  2025:\n    cba_version: x\n"
        + cap.format(v=154647000)
    )
    _, issues = cba.parse(write(tmp_path, body))
    assert issues == []
