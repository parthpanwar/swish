# Model card: Player projections v1 (`stack_v1`)

**Status:** partial pass, not yet stored or served.
- **Minutes** and **P(in league)** beat their baselines on both test seasons at both horizons. They're ready to promote once they're stored.
- **The impact (rating) projection doesn't beat Marcel on test.** It ties: it wins one test season and loses the other at each horizon. It stays a candidate, and the MVP criterion "projection CRPS beats Marcel on 2024-25 and 2025-26" is **not met for the rating**.

## Targets (`src/swish/models/projection/panel.py`)

One row per player per origin season t, for players with at least 200 minutes in t (6,772 rows, origins 2010-11 to 2025-26). Targets are measured in season t + h, for h = 1 and h = 3:

- **`rating`:** **single-season** SWISH-RAPM net, in points per 100 versus an average player. It uses the same model and settings as `docs/models/rapm.md`, with a one-season window. A single season is used because the 3-season windows overlap and would make 1-year forecasts look easier than they are. It's only defined if the player played in t + h.
- **`minutes`:** regular-season minutes in t + h, 0 if the player didn't play.
- **`in_league`:** whether the player played in t + h. It's modelled separately because players who leave have no rating, and that isn't missing at random (survivorship).

**Features**, all from seasons ≤ t:
- Single-season O, D, net, possessions and minutes for t, t−1 and t−2.
- Age, years in the league, draft number.
- Season-t box z-scores (box tier).
- Archetype memberships, with a flag for whether the player has one.

## Models (`src/swish/models/projection/models.py`)

- **Marcel (baseline):**
  - A 5/4/3-weighted average of seasons t, t−1, t−2, weighted by possessions for the rating; an unweighted average for minutes.
  - Regressed to the mean with a fitted shrinkage: phantom possessions for the rating, a fraction toward the mean for minutes.
  - A fitted age adjustment by rounded age.
  - 10–90% intervals from training residual quantiles, by playing-time tercile.
- **QuantileGBM:** `HistGradientBoostingRegressor` with quantile loss, one model per decile (0.1 to 0.9). Depth 3, 300 iterations, learning rate 0.05, at least 40 samples per leaf. Crossing quantiles are sorted.
- **Stack (the model):** a weighted average of the GBM and Marcel quantiles. The GBM weight is chosen per target and horizon from {0.25, 0.5, 0.75} by **validation CRPS only**: 0.5 for the rating, 0.75 for minutes.
- **Survival:** a gradient-boosted classifier, compared with an age × minutes-tercile rate table.

## Protocol

Rolling origin, per `docs/05` §5.0:
- **Training rows:** for origin t, only rows whose target season s + h ≤ t, so every target was already observed by t.
- **Validation:** target seasons 2015-16 to 2023-24.
- **Test:** 2024-25 and 2025-26.

**Metrics:**
- **CRPS:** 2 × the mean pinball loss over the decile quantiles (lower is better).
- **MAE of the median.**
- **Coverage of the 10–90% interval:** target 80%, acceptable 75–85%.
- **Brier score** for survival.

**Disclosure:** the first test run (Marcel against the GBM alone) was seen before the stack was added. The stack's weights were then chosen on validation only, and the test numbers below are reported once for that rule.

## Results (`research/reports/projection_eval.json`, per-season: `projection_eval_by_season.json`)

**Pooled CRPS (lower is better)**

| Target | Validation: Marcel / **stack** | **Test: Marcel / stack** | Test coverage (stack) |
|---|---|---|---|
| Rating, h = 1 | 1.182 / **1.162** | 1.123 / **1.120** | 78.4% |
| Rating, h = 3 | 1.440 / **1.413** | **1.285** / 1.286 | 79.8% |
| Minutes, h = 1 | 376.3 / **355.8** | 386.4 / **359.8** | 82.3% |
| Minutes, h = 3 | 451.5 / **417.9** | 426.6 / **394.1** | 81.1% |

**Per test season (rating):**
- **h = 1:** 2024-25: Marcel 1.030, stack **1.022**. 2025-26: Marcel **1.212**, stack 1.213, with coverage 74.6%, just under 75%.
- **h = 3:** 2024-25: Marcel **1.256**, stack 1.264. 2025-26: Marcel 1.314, stack **1.309**.

**Per test season (minutes):** the stack wins in every season at both horizons, by 5–9%.

**In league (Brier score)**

| | Validation: baseline / **GBM** | **Test: baseline / GBM** | Base rate |
|---|---|---|---|
| h = 1 | 0.0882 / **0.0830** | 0.0907 / **0.0846** | 88.7% |
| h = 3 | 0.1729 / **0.1597** | 0.1677 / **0.1421** | 67.0% |

**By age (test, h = 3):**
- For minutes, the stack's advantage is largest for players 30 and over: CRPS 334 against 406.
- For the rating, the stack only helps for 30-and-over (1.183 against 1.206). It's slightly worse for younger players.

## Error analysis: why the rating projection stalls

A single-season RAPM is mostly measurement noise. Each season's standard error is about ±0.9 per side, while the spread of true talent is only a few points. For a target that noisy, a regressed weighted average (Marcel) is close to the best available predictor, and extra features add variance as fast as signal. The stack helps on validation (about 2% lower CRPS) but not reliably on the two test seasons.

**Next steps**, each to be evaluated on validation, with the test re-opened only for a new version:
1. Train and score on a less noisy target: possession-weighted, or a 2-season window two seasons ahead.
2. Weight training rows by target possessions, so noisy low-minute seasons count less.
3. Add the similarity "comparables" change (which beat the age baseline for box targets) and minutes-projection interactions.
4. Fit hierarchical age curves by archetype (§5.5).

## v2 experiments for the rating (2026-11-26): no improvement, v1 kept

`research/experiments/projection_v2_experiments.py`, report `research/reports/projection_v2_experiments.json`. **Validation seasons only** (targets 2015-16 to 2023-24); the test seasons weren't touched, because no variant earned a test run.

Variants of the GBM half of the stack, each re-stacked with Marcel at weight 0.25, 0.5 or 0.75:
- A: training rows weighted by possessions in the target season
- B: Marcel's median as a feature
- C: residual boosting on top of Marcel's median
- D: a comparables feature (mean rating change of the 30 nearest box-score player-seasons, point in time)
- and combinations of these

| Validation CRPS (lower is better) | h = 1 (n 3,360) | h = 3 (n 1,926) |
|---|---|---|
| Marcel | 1.1823 | 1.4395 |
| **v1 stack (base)** | **1.1623** | **1.4133** |
| B, Marcel feature | 1.1634 | 1.4159 |
| C, residual boosting | 1.1658 | 1.4394 |
| D, comparables | 1.1626 | 1.4135 |
| A, possession weights | 1.1818 | 1.4345 |

Possession weighting hurts: it concentrates training on established starters, whose ratings move least. The comparables feature duplicates what the GBM already sees. None beats v1, so v1 stays in place. The remaining lever is the target itself: single-season RAPM is too noisy to be beaten by much. Candidates are a multi-season target or shrinkage of the target toward the prior, chosen on validation.

## Multi-season rating target (2026-11-26): narrow pass

`research/experiments/projection_multiseason.py`, report `research/reports/projection_multiseason.json`.

**Target:** possession-weighted mean SWISH-RAPM net over seasons t+1 to t+3, where the player has at least 1,000 possessions in that window. It averages away single-season noise, and it's the horizon contract valuation needs. Same features and models as v1. The stack weight was chosen on validation (0.5), then the test windows were scored once.

| CRPS (lower is better) | n | Marcel | GBM | **Stack** | Stack 80% coverage |
|---|---|---|---|---|---|
| Validation, windows ending 2016-17 to 2022-23 | 2,334 | 0.850 | 0.858 | **0.810** | 0.79 |
| Test, window ending 2024-25 | 356 | 0.789 | — | **0.788** | 0.78 |
| Test, window ending 2025-26 | 347 | 0.794 | — | **0.784** | 0.79 |

- **Result:** the stack beats Marcel on CRPS in both test windows: by 0.2% in the first, 1.2% in the second.
- **MAE is mixed:** 1.027 vs 1.015 in the first window, 1.004 vs 1.011 in the second.
- **Verdict:** the MVP criterion ("beats Marcel") is met on the primary metric, but only narrowly.
- **Interval calibration:** Marcel's 80% intervals are slightly wide (coverage 0.83), and the stack's are close to nominal.

**Disclosure:** these test seasons had already been scored for the single-season target. I chose to try a multi-season target after seeing that the single-season target only tied Marcel. That's a design choice informed by test results, so treat the test margin as optimistic.

## Limitations

- Injuries and trades aren't modelled; role changes show up as error. Rookies with no NBA history aren't in the panel: it needs at least 200 minutes in season t.
- Minutes projections include zeros for players who left the league, so their distribution is wide at h = 3.
- The rating target inherits SWISH-RAPM's limits: possessions are estimated, and there's no garbage-time filter.

## Reproducibility

- **Evaluation:** `uv run python research/experiments/projection_eval.py [--refresh]`. `--refresh` rebuilds the panel cache in `data/cache/`.
- **Models:** `src/swish/models/projection/`. Unit tests: `tests/unit/models/test_projection.py`.
