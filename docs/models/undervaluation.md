# Model card: Basketball undervaluation (`ridge_conventional_v1`)

**Status:** `production` (2026-11-26), `ml.models.model_id = 5`. The score adds information about future value on the held-out seasons (below). This is the first of the two scores in `docs/05` §5.7; the second, contract surplus, needs Phase 4 valuation.

## What it measures

How much more (or less) a player contributes than their box-score reputation suggests.

- **Value:** SWISH-RAPM net (the window ending in that season) × the player's possessions that season ÷ 100. This is impact points added versus an average player.
- **Conventional value:** a ridge regression of value on what people notice. It's fitted on 2012-13 to 2020-21 player-seasons with at least 500 minutes. The inputs are:
  - points, rebounds and assists per game
  - minutes per game and games played
  - the main team's win %
  - age

  All-Star selections aren't in SWISH's data and are left out.
- **Undervaluation:** value minus conventional value.
- **Drivers:** the model is linear, so each feature's contribution to the conventional estimate (coefficient × (x − training mean)) is exact. The three largest are stored as drivers.
- **Percentile:** the score's rank within its season.

## Usefulness test (`src/swish/models/undervaluation/score.py`)

**Question:** does undervaluation in season t predict value in season **t + 3** beyond the conventional estimate?

**Why t + 3:** value comes from 3-season RAPM windows. Windows ending in t and t + 1 share two seasons, so a t + 1 test would be inflated by overlap; my first t + 1 check showed +0.24 for exactly that reason, and it isn't used. t + 3 is the first window with no overlap.

| value(t+3) ~ … | Pairs | Conventional only (R²) | + undervaluation (R²) | **Gain** | Coefficient on undervaluation |
|---|---|---|---|---|---|
| Validation: t = 2013-14 → 2020-21 | 1,683 | 0.291 | 0.403 | **+0.112** | 0.51 |
| **Test: t = 2021-22, 2022-23 (value in 2024-25, 2025-26)** | 446 | 0.241 | 0.348 | **+0.107** | 0.53 |

About half of a player's undervaluation persists three seasons later, consistently on validation and test.

## Reading the score (2024-25 examples)

- **Most undervalued:** Gilgeous-Alexander and Jokić. The linear conventional model can't reach superstar magnitude, so the very best players always score high. After them come Derrick White (+117), Keon Ellis (+111), Haliburton, Toumani Camara and Kentavious Caldwell-Pope: role players whose impact outruns their box score.
- **Most overvalued** (box score above impact): Kyle Kuzma, Jalen Green, Russell Westbrook, Keyonte George, Bennedict Mathurin.

## Limitations

- **Stars:** the score mixes "underrated role player" with "superstar beyond a linear model". Use the percentile together with the conventional value. A per-minute or nonlinear conventional model is a v2 idea.
- **Inherited from RAPM:** possessions are estimated and the standard errors are wide. A single season's undervaluation for a low-minute player is mostly noise.
- **Missing reputation signals:** All-Star history, awards and salary.
- **Scope:** players with at least 500 minutes, seasons 2012-13 to 2025-26.

## Reproducibility

- **Command:** `uv run swish ml undervaluation`. It uses the production RAPM model and stores the metrics above in `ml.models`.
- **Scores:** `ml.player_undervaluation`.
