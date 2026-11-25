"""The salary ASSUMPTION LAYER (docs/02-data-sources.md §2.3).

Public reporting rarely gives season-by-season salaries, so the cap engine needs labelled
estimates. Every contract-season gets at most one estimate of its cap hit, with a range and a
method. In priority order:

1. ``observed_exact``: reported to the dollar. No range.
2. ``observed_rounded``: reported like "$9MM". The range is ± half the rounding unit.
3. ``rookie_scale``: first-round rookie-scale contract. Point = 120% of the slot's scale (what
   first-rounders almost always sign for); range 80%-120% (what the CBA allows).
4. ``reported_total_split``: a reported headline total (e.g. "two years, $18M") minus the seasons
   already estimated, split across the rest. Point = flat. The range comes from the CBA's limit
   on raises/declines (taken as 8% of the first-year salary a season, the Bird-rights maximum)
   and the rounding of the headline total.
5. ``two_way_excluded``: two-way contracts do not count against the salary cap, so $0.

Anything else gets no estimate, and payroll reports it as missing. Cap hit is taken to equal
base salary: incentive bonuses are not reported and not modelled.
"""

from __future__ import annotations

from dataclasses import dataclass

ASSUMPTION_VERSION = "v1"
MAX_ANNUAL_CHANGE = 0.08  # raise/decline limit, as a share of first-year salary
ROOKIE_MIN_SHARE = 80 / 120  # scale table holds 120%; the CBA floor is 80%


@dataclass(frozen=True)
class Estimate:
    method: str
    estimate: int
    low: int
    high: int
    basis: str


def rounding_half_unit(value: int) -> int:
    """Half the rounding unit implied by a reported figure: $9,000,000 -> ±$500,000;
    $40,800,000 -> ±$50,000. The unit is capped at $1M."""
    unit = 1
    while unit < 1_000_000 and value % (unit * 10) == 0:
        unit *= 10
    return unit // 2 if unit > 1 else 0


def observed(salary: int, precision: str) -> Estimate:
    if precision == "exact":
        return Estimate("observed_exact", salary, salary, salary, "reported salary (exact)")
    half = rounding_half_unit(salary)
    return Estimate(
        "observed_rounded",
        salary,
        salary - half,
        salary + half,
        f"reported salary, rounded (±${half:,})",
    )


def rookie_scale(salary_120pct: int, pick: int, draft_year: int) -> Estimate:
    low = round(salary_120pct * ROOKIE_MIN_SHARE)
    return Estimate(
        "rookie_scale",
        salary_120pct,
        low,
        salary_120pct,
        f"120% of the {draft_year} rookie scale for pick {pick} (CBA allows 80-120%)",
    )


def two_way() -> Estimate:
    return Estimate("two_way_excluded", 0, 0, 0, "two-way contracts do not count against the cap")


def _tent(k: int, peak: int, step: float) -> list[float]:
    """Season multipliers of year-1 salary: change by ``step`` each season up to ``peak``, then
    by ``-step`` after it (with ``step`` negative, a valley)."""
    return [1 + step * min(i, peak) - step * max(0, i - peak) for i in range(k)]


def split_total(remaining: int, seasons: int, uncertainty: int) -> list[Estimate]:
    """Split ``remaining`` dollars over ``seasons`` consecutive seasons.

    The point estimate is flat. The CBA lets each season's salary change by up to
    ``MAX_ANNUAL_CHANGE`` of the first-year salary, and the changes need not be equal. So the
    highest a season can be (for a fixed total) is the "tent" that rises at the maximum rate up to
    that season and falls at the maximum rate after it; the lowest is the inverted tent. The
    total itself may be anywhere in ``remaining ± uncertainty``.
    """
    if seasons <= 0 or remaining <= 0:
        return []
    k = seasons
    point = round(remaining / k)
    out = []
    for j in range(k):
        up = _tent(k, j, MAX_ANNUAL_CHANGE)
        down = _tent(k, j, -MAX_ANNUAL_CHANGE)
        high = (remaining + uncertainty) * up[j] / sum(up)
        low = (remaining - uncertainty) * down[j] / sum(down)
        out.append(
            Estimate(
                "reported_total_split",
                point,
                min(point, round(low)),
                max(point, round(high)),
                f"reported total minus known seasons (${remaining:,}) split evenly over {k} "
                f"season(s); range allows yearly changes up to {MAX_ANNUAL_CHANGE:.0%} of year 1",
            )
        )
    return out
