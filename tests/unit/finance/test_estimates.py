from pathlib import Path

import pytest

from swish.finance import estimates as est
from swish.ingest.sources.curated import minimum_scale, rookie_scale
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
    assert blocking(issues) == [] and len(rows) == 4 * 30 * 4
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


def test_max_salary_designated_rookie_and_supermax() -> None:
    # 2024-25 cap = $140,588,000. Year 3 (season index 2) with 8% annual raises.
    # Point is 30% ($42,176,400 * 1.16 = $48,924,624)
    # Range allows 25% min without All-NBA ($35,147,000 * 1.16 = $40,770,520)
    e = est.max_salary(
        140_588_000, 2, tier_share=0.30, tier_range=(0.25, 0.30), basis_note="; Rose Rule"
    )
    assert e.method == "max_salary"
    assert e.estimate == 48_924_624
    assert e.low == 40_770_520
    assert e.high == 48_924_624
    assert "Rose Rule" in e.basis

    # Supermax 35% of $136,021,000 in Year 4 (season index 3) with 8% raises:
    # $47,607,350 * 1.24 = $59,033,114
    s = est.max_salary(136_021_000, 3, tier_share=0.35, basis_note="; supermax")
    assert s.estimate == s.low == s.high == 59_033_114


def test_minimum_scale_estimate() -> None:
    e = est.minimum_scale(3_876_529, 10, "2026-27")
    assert e.method == "minimum_scale"
    assert e.estimate == e.low == e.high == 3_876_529
    assert "10 year(s) of service" in e.basis


def test_incentive_split_bounds_base_and_allows_tent_raises() -> None:
    parts = est.incentive_split(108_000_000, 4)
    assert len(parts) == 4
    assert all(p.estimate == 27_000_000 for p in parts)
    # Base compensation total is at least 108M / 1.15 = ~93.9M
    assert all(p.low < p.estimate < p.high for p in parts)
    assert est.incentive_split(0, 4) == []


def test_repo_minimum_scale_file_is_valid() -> None:
    rows, issues = minimum_scale.parse(REPO / "data/curated/cba/minimum_scale.yaml")
    assert blocking(issues) == []
    # 4 seasons (2023, 2024, 2025, 2026) * 11 YOS tiers (0 to 10) = 44 rows
    assert len(rows) == 4 * 11
    row_2026_10 = next(r for r in rows if (r["season_id"], r["years_of_service"]) == (2026, 10))
    assert row_2026_10["salary_usd"] == 3_876_529
