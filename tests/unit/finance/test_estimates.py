from pathlib import Path

import pytest

from swish.finance import estimates as est
from swish.ingest.sources.curated import rookie_scale
from swish.ingest.sources.curated.common import blocking

REPO = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    ("value", "half"),
    [
        (9_000_000, 500_000),
        (40_800_000, 50_000),
        (15_500_000, 50_000),
        (5_414_034, 0),
        (19_000_000, 500_000),
    ],
)
def test_rounding_half_unit(value: int, half: int) -> None:
    assert est.rounding_half_unit(value) == half


def test_observed_exact_and_rounded() -> None:
    assert est.observed(5_414_034, "exact") == est.Estimate(
        "observed_exact", 5_414_034, 5_414_034, 5_414_034, "reported salary (exact)"
    )
    e = est.observed(9_000_000, "rounded")
    assert (e.low, e.estimate, e.high) == (8_500_000, 9_000_000, 9_500_000)


def test_rookie_scale_range_is_80_to_120_percent() -> None:
    e = est.rookie_scale(8_787_000, 6, 2026)
    assert e.estimate == e.high == 8_787_000
    assert e.low == round(8_787_000 * 80 / 120)


def test_split_is_flat_and_range_bounds_the_point() -> None:
    parts = est.split_total(20_000_000, 2, 500_000)
    assert [p.estimate for p in parts] == [10_000_000, 10_000_000]
    assert all(p.low < p.estimate < p.high for p in parts)
    # Year 1 is highest under the steepest decline, year 2 under the steepest raise.
    assert parts[0].high > 10_250_000 and parts[1].high > 10_250_000


def test_split_ranges_respect_the_raise_limit() -> None:
    (only,) = est.split_total(9_000_000, 1, 0)
    assert only.low == only.estimate == only.high == 9_000_000
    first, _ = est.split_total(10_000_000, 2, 0)
    # With an 8% raise: s1 + 1.08 s1 = 10M -> s1 = 4.807..M; with an 8% cut: s1 = 5.208..M.
    assert first.low == round(10_000_000 / 2.08) and first.high == round(10_000_000 / 1.92)


def test_split_handles_nothing_left() -> None:
    assert est.split_total(0, 2, 0) == [] and est.split_total(5, 0, 0) == []


def test_repo_rookie_scale_file_is_valid() -> None:
    rows, issues = rookie_scale.parse(REPO / "data/curated/cba/rookie_scale.yaml")
    assert blocking(issues) == [] and len(rows) == 3 * 30 * 4
    brown = next(
        r for r in rows if (r["draft_year"], r["pick"], r["contract_year"]) == (2026, 6, 1)
    )
    assert brown["salary_120pct"] == 8_787_000 and brown["season_id"] == 2026


def test_rookie_scale_rejects_out_of_order_picks(tmp_path: Path) -> None:
    picks = "\n".join(
        f"      {p}: [{100 - p}, {101 - p + 30}, {102 - p + 60}, {103 - p + 90}]"
        for p in range(1, 31)
    )
    bad = picks.replace("      2: [98,", "      2: [999,")
    path = tmp_path / "s.yaml"
    path.write_text(
        "percent_of_scale: 120\ndrafts:\n  2026:\n    source: https://e.x\n"
        f"    seasons: [2026-27, 2027-28, 2028-29, 2029-30]\n    picks:\n{bad}\n"
    )
    _, issues = rookie_scale.parse(path)
    assert any("below the pick before" in i.message for i in blocking(issues))


def test_middle_season_range_allows_unequal_raises() -> None:
    # Five seasons: the middle one must not collapse to the average. Max case: +8% of year 1 for
    # two seasons, then -8% for two: multipliers 1, 1.08, 1.16, 1.08, 1.00 (sum 5.32).
    parts = est.split_total(100_000_000, 5, 0)
    middle = parts[2]
    assert middle.high == round(100_000_000 * 1.16 / 5.32)
    assert middle.low == round(100_000_000 * 0.84 / 4.68)
    assert middle.high - middle.low > 3_000_000  # the equal-raise model gave ~0 here


def test_payroll_abbreviation_does_not_match_names() -> None:
    import inspect

    from swish.finance import payroll

    assert "abbreviation = upper(:q)" in inspect.getsource(payroll.team_payroll)
