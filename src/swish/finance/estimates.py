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
MAX_INCENTIVE_BONUS_SHARE = 0.15  # CBA Art. II §3(c): max 15% incentive bonus of base salary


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


def minimum_scale(salary: int, yos: int, season_label: str) -> Estimate:
    return Estimate(
        "minimum_scale",
        salary,
        salary,
        salary,
        f"minimum salary scale for {yos} year(s) of service ({season_label})",
    )


def max_salary(
    cap_year1: int,
    season_index: int,
    tier_share: float = 0.30,
    tier_range: tuple[float, float] | None = None,
    raise_pct: float = MAX_ANNUAL_CHANGE,
    basis_note: str = "",
) -> Estimate:
    """Estimate a max contract's salary for a given season.

    Under CBA Art. II §7, max starting salary is 25%, 30% or 35% of the year-1 salary cap based on
    experience and criteria (Designated Rookie / Rose Rule up to 30%, Supermax 35%), with annual
    raises up to 8% of the first-year salary.
    """
    first_year_salary = round(cap_year1 * tier_share)
    point = round(first_year_salary * (1 + season_index * raise_pct))
    if tier_range is not None:
        low_y1 = round(cap_year1 * tier_range[0])
        high_y1 = round(cap_year1 * tier_range[1])
        low = round(low_y1 * (1 + season_index * raise_pct))
        high = round(high_y1 * (1 + season_index * raise_pct))
    else:
        low = point
        high = point
    return Estimate(
        "max_salary",
        point,
        low,
        high,
        f"Year {season_index + 1} of max contract ({tier_share:.0%} of year-1 cap "
        f"${cap_year1:,} with {raise_pct:.0%} annual raises{basis_note})",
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


def incentive_split(
    total_with_incentives: int, seasons: int, max_bonus_pct: float = MAX_INCENTIVE_BONUS_SHARE
) -> list[Estimate]:
    """Split a reported 'up to $X with incentives' total over ``seasons`` consecutive seasons.

    Under CBA Art. II §3(c), performance incentives cannot exceed 15% of regular salary,
    bounding base salary from below at total / (1 + max_bonus_pct).
    """
    if seasons <= 0 or total_with_incentives <= 0:
        return []
    k = seasons
    base_floor = round(total_with_incentives / (1 + max_bonus_pct))
    point = round(total_with_incentives / k)
    out = []
    for j in range(k):
        up = _tent(k, j, MAX_ANNUAL_CHANGE)
        down = _tent(k, j, -MAX_ANNUAL_CHANGE)
        high = total_with_incentives * up[j] / sum(up)
        low = base_floor * down[j] / sum(down)
        out.append(
            Estimate(
                "incentive_split",
                point,
                min(point, round(low)),
                max(point, round(high)),
                f"reported headline total up to ${total_with_incentives:,} with incentives "
                f"split flat; range bounds base under CBA {max_bonus_pct:.0%} bonus and 8% raises",
            )
        )
    return out
