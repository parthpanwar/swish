"""Exception availability on synthetic thresholds."""

from __future__ import annotations

from swish.finance.exceptions import team_exceptions

M = 1_000_000
TH = {"salary_cap": 150 * M, "first_apron": 190 * M, "second_apron": 200 * M}
AMT = {"non_taxpayer_mle": 14 * M, "taxpayer_mle": 6 * M, "room_mle": 9 * M,
       "bi_annual_exception": 5 * M}  # fmt: skip


def status(payroll: int, low: int | None = None, high: int | None = None) -> dict[str, str]:
    r = team_exceptions(payroll, low or payroll, high or payroll, AMT, TH)
    return {e.name: e.status for e in r}


def test_positions() -> None:
    assert status(120 * M) == {
        "non_taxpayer_mle": "unavailable",  # 30M under the cap: 6(n)(1), room applies
        "taxpayer_mle": "unavailable",
        "room_mle": "available",
        "bi_annual_exception": "unavailable",
    }
    assert status(140 * M)["non_taxpayer_mle"] == "available"  # within 14M of the cap
    assert status(170 * M)["non_taxpayer_mle"] == "available"
    assert status(180 * M)["non_taxpayer_mle"] == "partial"  # only 10M of headroom
    s = status(192 * M)
    assert s["non_taxpayer_mle"] == "unavailable" and s["taxpayer_mle"] == "available"
    assert s["bi_annual_exception"] == "unavailable"
    assert status(201 * M)["taxpayer_mle"] == "unavailable"


def test_range_straddling_a_threshold_is_uncertain() -> None:
    assert status(188 * M, 180 * M, 195 * M)["non_taxpayer_mle"] == "uncertain"
