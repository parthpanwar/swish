# Model card: SWISH-RAPM (`swish_rapm_v1`)

**Status:** `production` (promoted 2026-11-26), `ml.models.model_id = 3`. It beats every baseline on both held-out test seasons (below).

## Target

Each player's impact in **points per 100 possessions**:
- **O:** points added on offence.
- **D:** points prevented on defence (positive is good).
- **Net:** O + D.

Ratings are relative to an average player. Each **season window** has its own rating, using that season and the two before it (point-in-time). Stored in `ml.player_ratings` with standard errors and the player's possessions that season.

## Data

`stats.lineup_stints`: regular season only, `quality_flag = ok`, possessions > 0, 2010-11 onward.

- **Coverage:** 20,752 of 20,763 played games (99.9%).
- **Sources:**
  - 2023-24 onward: NBA Stats `playbyplayv3`.
  - 2010-11 to 2022-23: the identical feed via SportsDataverse's `nba_stats_pbp` release, which matched our own loads exactly on 647 games.
- **Stints:** built by SWISH's own stint builder (ADR 0001). Stint points equal box-score points in 41,483 of 41,504 team-games; the rest are flagged and excluded.
- **Possessions:** each stint's possessions are an **estimate**: the Oliver formula, averaged over both teams.

## Model

**Observations:** each stint gives two observations, one per team on offence:

`100 × pts / poss = b0 + Σ O(offence five) − Σ D(defence five)`

weighted by possessions.

**Fit:** weighted ridge regression toward a prior. It's solved in closed form. Standard errors come from the Bayesian-ridge reading σ²(X'WX + λI)⁻¹.

**Season decay:** a window ending in season t weights seasons t, t−1 and t−2 by 1, 0.75 and 0.5625.

**Box-score prior (the "SWISH" part):**
- **What it is:** an SPM-style ridge regression (α = 100) of **plain RAPM** on box-tier features from feature set `player_season_v1` plus log minutes.
- **Point-in-time:** for the window ending in t, the prior is fitted only on windows ending **before t**, using player-seasons with at least 1,500 possessions. It's then applied to each player's latest box season ≤ t.
- **Effect:** players with little data are pulled toward what their box score suggests, instead of toward zero.

**Hyperparameters** (chosen on validation only):
- Ridge λ = 8,000 for SWISH-RAPM (3,000 for the plain RAPM used to build prior targets).
- Decay 0.75, prior α = 100 (α barely matters).
- Grid 1 put the best λ at its upper edge, so grid 2 extended λ to 60,000. λ = 8,000 remained the validation optimum. The test results had already been seen when grid 2 was run; the selection itself used validation only.

## Validation protocol and results (`research/reports/rapm_eval.json`)

**Task:** out-of-sample lineup prediction (`docs/05` §5.3). Ratings fitted on data through season t predict every regular-season stint of season t+1. The score is **possession-weighted RMSE** of points per 100. Players without a rating count as average.

**Baselines:**
- League average.
- On/off (shrunk, single season).
- Plain ridge RAPM (zero prior, same window and decay, tuned separately).

| Weighted RMSE (points per 100) | League avg | On/off | Plain RAPM | **SWISH-RAPM** |
|---|---|---|---|---|
| Validation mean (predicting 2014-15 → 2023-24) | 66.061 | 65.990 | 65.922 | **65.906** |
| **Test: predicting 2024-25** | 67.180 | 67.105 | 67.025 | **66.987** |
| **Test: predicting 2025-26** | 68.745 | 68.665 | 68.595 | **68.582** |

**Reading the numbers:**
- A single 3-possession stint is mostly noise, so absolute RMSE barely moves. What matters is the **reduction against league average**.
- On test, SWISH-RAPM cuts 0.193 and 0.163 points per 100, against 0.155 and 0.150 for plain RAPM and 0.075 and 0.080 for on/off. That's 24% and 9% more than plain RAPM, and more than double on/off.
- On validation it's best in 8 of 10 seasons. It loses narrowly to plain RAPM when predicting 2017-18 and 2018-19.

## Sanity check (2024-25 window, players with more than 3,000 possessions)

- **Top net:** Jokić +9.8 (O +7.7, D +2.0), Gilgeous-Alexander +8.7, Antetokounmpo +6.8, Dončić +6.2, Haliburton +5.0, Wembanyama +4.8 (almost all defence: D +4.5), Derrick White +4.7.
- **Typical standard error:** about ±0.9 per side.

## Interpretability

O and D are in points per 100 possessions, so a +5 net player on the floor for an average lineup is worth about 5 points per 100 over an average replacement. Standard errors are reported for every rating. Players who always share the floor (collinear pairs) keep wide intervals; that's the honest answer, not a bug.

## Limitations

- **Possession estimates:** possessions per stint are estimated (Oliver), not counted. Points are exact from the feed.
- **No context adjustments yet:** no home court, garbage time or rest adjustment. The blueprint's garbage-time filter is a v2 item.
- **Regular season only:** playoffs aren't used.
- **Rookies:** before a player's first box season, the prior is 0 (average). In their first window, a rookie's rating leans on that season's box score.
- **Sample size:** single-window ratings for players under about 1,500 possessions are mostly prior. Use the standard errors.

## Reproducibility

- **Evaluation:** `uv run python research/experiments/rapm_eval.py`, which writes `research/reports/rapm_eval.json`. Grid 1's results are in `rapm_eval_grid1.json`.
- **Storage:** `uv run swish ml rapm --last 2025`, which reads the chosen settings from the report and stores the windows from 2012-13 to 2025-26.
- **Run record:** `ml.models` row 3 holds the parameters, code version, and validation and test metrics.
