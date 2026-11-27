# Model card: Team strength, season simulation and franchise outlook

**Status:** in use (2026-11-27).

| Piece | Code | Surfaces |
|---|---|---|
| Team strength | `src/swish/models/team_strength/model.py` | (input to the simulations) |
| Season simulation | `src/swish/models/team_strength/season.py` | `swish sim season`; `sim.season_runs` and `sim.team_outcomes`; `/sim/season`; `/season` page |
| Ten-season franchise outlook | `src/swish/models/franchise/multiseason.py` | `/sim/franchise`; team-page outlook |
| Daily refresh | Dagster `daily_models` job | 11:00 ET |

Every number these produce is **simulated** and labelled that way.

## Team strength (docs/05 §5.8)

**Raw rating** = 5 × the minutes-weighted mean SWISH-RAPM net of the players a team starts the season with:
- **Ratings:** the window ending the previous season.
- **Weights:** last season's minutes.
- **Unrated players:** replacement level, weighted at the median first-year minutes.

**Calibration:** MOV = a + b × raw, fitted on earlier seasons only. For 2026-27: MOV = −2.51 + 0.793 × raw, residual SD 3.63.

**Backtest, 2015-16 to 2025-26 (330 team-seasons), RMSE of season margin:**

| Model | Last season's margin regressed one third to the mean |
|---|---|
| **3.66** | 4.05 |

The model is better in 10 of 11 seasons. Caveat: season-start rosters are known when the prediction is made, which is a mild leak a true preseason forecast wouldn't have.

## Season simulation

**How it works:**
- **Strength update:** each team's preseason rating is updated with this season's margins through a normal-normal update (prior SD 3.63, game SD 13.77, home court 1.86 points).
- **Each of 10,000 iterations:**
  1. Draw team strengths.
  2. Play the remaining NBA schedule (930 games as of 2026-11-27).
  3. Seed each conference, with ties broken at random.
  4. Play the play-in (7v8, 9v10, then loser vs winner) and best-of-seven playoffs (2-2-1-1-1).
  5. Draw the 2027 "3-2-1" lottery (`data/curated/draft/lottery_2027.yaml`).

**Lottery check:** the simulator reproduces the NBA's own odds table (3-2-1 Lottery PDF) to rounding.
- The worst three teams' average pick is 8.1 in both.
- The seven other non-play-in teams average 7.4 in both.
- The 9th/10th play-in seeds average 9.1 in both.
- The 7v8 play-in losers average 11.6 in SWISH vs 11.7 in the NBA's table.

**Restrictions applied:**
- Washington's own pick can't be No. 1 (it was No. 1 in 2026).
- Utah's own pick can't be top five (top five in both 2025 and 2026).

**Opening-night backtest, 2015-16 to 2025-26:**

| Check | Result | Target or baseline |
|---|---|---|
| Actual wins inside the simulated 80% band | 81.8% of team-seasons | 80% |
| Mean absolute error of wins | 6.75 | — |
| P(playoffs) Brier score | **0.159** | 0.213 (last season's playoff status) |

The baseline's rates are in-sample, which favours it.

**Limitations:**
- **Fixed rosters:** no injuries or trades during the simulation.
- **Missing games:** NBA Cup knockout games aren't scheduled yet, so most teams play 80 of 82.
- **Tiebreaks are random,** not the NBA's rules.
- **Second round** of the draft isn't simulated.

## Ten-season franchise outlook (docs/05 §5.9)

**Each simulated season:**
1. **Ages players** along an empirical age curve (from 4,364 consecutive player-seasons).
2. **Expires contracts** per the ledger. A player re-signs with probability `resign_p` (default 0.6) if he's above replacement; otherwise a replacement-level player takes his minutes.
3. **Re-centres** the league to average strength 0.
4. **Draws wins** for each team.

**Speed:** 10 seasons × 10,000 iterations in about 1 s; the Phase 5 target is < 60 s, and a test enforces it.

**Policies are labelled assumptions:** no trades, no free-agent stars, no draft beyond replacement rookies. Seasons beyond year 3 are flagged speculative.

**Not validated:** the coverage test on historical starting points needs historical contracts, which the ledger (current deals only) doesn't have.
