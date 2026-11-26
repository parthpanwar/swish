# Model card: Historical trade backtest (players only)

**Status:** report (2026-11-27).
- **Code:** `src/swish/trade/backtest.py`
- **Run:** `uv run python -m research.experiments.trade_backtest`
- **Report:** `research/reports/trade_backtest.json`

This is the Phase 4 exit requirement "backtest report published, including where the model loses to its baselines" (`docs/05` §5.11).

## Setup

- **Trades:** every two-team trade in the NBA.com player-movement feed, July 2015 to June 2023, with players moving: **183 trades**. The 2023 cut-off leaves two full seasons of outcomes.
- **Prediction, point in time:** each player's expected points above replacement (PAR) = (latest SWISH-RAPM net in a window ending ≤ s−1, minus replacement) × mean possessions over his last three rated seasons. Every input has season ≤ s−1, and the code asserts this (the look-ahead guard).
- **Realised:** the player's PAR in seasons s+1 and s+2, wherever he played.
- **Scoring:** side value = PAR received − PAR sent. Each trade is scored once.
- **Players only:** picks, cash and cap relief aren't in the feed's detail, so this tests player valuation, not whole trades.

## Results

| Metric | SWISH | Baseline: got the best scorer | Baseline: Δ points per game |
|---|---|---|---|
| Spearman, predicted vs realised Δ (183 trades) | **0.31** | — | 0.02 |
| Picks the winner, clear trades (\|realised Δ\| ≥ 50 PAR, 96 trades) | 59.4% | **59.4% (tie)** | 49.0% |

**Calibration** (predicted quintiles, mirrored):

| Predicted Δ (mean) | −141 | −39 | 0 | +39 | +142 |
|---|---|---|---|---|---|
| Realised Δ (mean) | −68 | −13 | 0 | +14 | +68 |

## v2: age-aware expected PAR (2026-11-27)

The prediction becomes the expected-PAR model (`src/swish/models/valuation/expected.py`). It's refitted for each trade season on player-seasons whose outcome was known before the trade (season ≤ s−3), so there's no leakage.

| Metric | Raw PAR (v1) | **Expected PAR (v2)** | Best-scorer baseline |
|---|---|---|---|
| Spearman (183 trades) | 0.31 | 0.31 | — |
| Picks the winner, clear trades | 59.4% | **63.5%** | 59.4% |
| Calibration slope (realised on predicted; 1 = calibrated) | 0.48 | **0.63** | — |

SWISH now beats the "got the best scorer" heuristic on clear trades instead of tying it. It's still over-confident, about 1.6x.

## Where SWISH loses or doesn't win

- **Picking winners (v1):** on clear trades v1 only **tied** the "team that got the best scorer wins" heuristic. v2 beats it (63.5% vs 59.4%), on a small sample.
- **Over-confidence:** realised gaps are about half of predicted. Predictions should be shrunk by roughly 0.5: three-season possessions overstate future playing time, and there's no aging yet.
- **Small sample:** for two-player swaps, Spearman drops to 0.22.

## What this doesn't cover

- **Not in the data:** picks, cash, salary relief and team context. Trades made for cap space or picks look like "losses" here.
- **No significance tests:** the sample is small (183), so differences of a few points aren't significant.
