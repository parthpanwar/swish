# 5. ML Research and Modelling Plan

Each model gets a model card at `docs/models/<name>.md` with these fields: **target, baseline, features, split, metrics, error analysis, interpretability, limitations, reproducibility (MLflow run + feature_set_version + seed)**. A model can't serve production traffic until its card is complete and it beats its baseline on the held-out seasons.

## 5.0 Validation protocol (shared by all models)

- **Rolling-origin, season-based.** Train on seasons ≤ *t*, validate on *t+1*. Roll *t* from 2014 to 2023, and keep **2024-25 and 2025-26 untouched as the final test**, opened once per model version.
- **No random splits** of player-seasons. Grouped splits by player are used only where a model has no time element (for example, checking an embedding's self-retrieval).
- **Point-in-time features.** The feature builder takes an `as_of_date` and refuses to read any row with `recorded_at > as_of_date`.
- **Minutes filter is part of the model.** Small samples are handled with empirical-Bayes shrinkage, not by dropping players, and the shrinkage prior is fitted only on training seasons.
- **Era adjustment.** Rate features are standardised within each season (z-scores, or league-relative ratios), so the 2026 three-point environment isn't compared raw with the 2012 one.

---

## 5.1 Feature engineering (Player DNA base)

Feature groups for each player-season. Every group is documented in `metric_catalog`.

| Group | Features (per 100 possessions or share-of-total unless noted) | Coverage |
|---|---|---|
| Scoring volume and efficiency | PTS/100, TS%, rTS% (vs league), FTr, USG% | 1996+ |
| Shot diet | Shares of FGA at rim / short mid / long mid / corner 3 / above-break 3. Assisted rate on 2s and 3s. | 1996+ (shot locations) |
| Creation | AST%, potential assists/100, drives/100, time of possession, pull-up 3PA share, catch-and-shoot share | 2013+ |
| Ball security | TOV%, AST/TOV | 1996+ |
| Rebounding | OREB%, DREB% | 1996+ |
| Defence (box and tracking) | STL%, BLK%, PF/100, rim DFG% vs expected, contests/100, deflections/100 | box 1996+, tracking 2013+/2016+ |
| Impact | SWISH-RAPM (see §5.3), on/off net rating (shrunk) | 1997+ (play-by-play) |
| Physical / context | Age at Feb 1, height, weight, listed position (for context only, never a clustering input), minutes share, team pace | all |

**Missing tracking data** before 2013-14 is handled with two model tiers: *box-only* for all seasons, *full* from 2013-14 on. Every output records which tier it used.

---

## 5.2 Archetype discovery (unsupervised)

- **Population:** player-seasons with ≥ 500 minutes, 2013-14 → present for the full tier.
- **Pipeline:** standardised features → feature-group weighting (each group counts equally, so a group with 8 features can't drown out one with 2) → PCA (keep components to 90% variance) → clustering.
- **Candidates:** K-Means, Ward agglomerative, **Gaussian mixture with full covariance** (preferred because players are blends, and soft membership is the honest answer), and HDBSCAN on a UMAP embedding as an exploratory comparison.
- **Model selection:** BIC for the GMM over K ∈ [6, 20]. Silhouette and Davies–Bouldin across methods. **Bootstrap stability**: refit on 100 resamples and measure adjusted Rand index against the reference fit. We keep K only if its median ARI ≥ 0.6.
- **Temporal stability check:** what fraction of players keep their main archetype year over year, compared with how much their features actually changed. This separates real role changes from cluster noise.
- **Interpretation comes after fitting.** Each cluster gets a centroid profile (feature z-scores) and its nearest real players. Labels like "Movement Shooter" are written by a human from those profiles and stored in `ml.archetype_definitions` with their justification. Labels are never inputs.
- **Phase 3b, learned embeddings:** a small PyTorch encoder trained contrastively. Positive pairs are the same player in adjacent seasons, and negatives come from the batch. We judge it against the PCA space on retrieval metrics (§5.3).
- **UMAP** is used **only for visualisation**. It doesn't drive any cluster decision.

## 5.3 Impact metric: SWISH-RAPM (our own, no licence needed)

We build the impact backbone ourselves so we don't depend on EPM.

- **Target:** points per 100 possessions differential of each stint, from `lineup_stints`.
- **Model:** ridge regression with offence and defence components. **Box-score prior**: the ridge shrinks toward a box-score prediction (a fitted, SPM-style regression of the prior season's RAPM on box stats), not toward zero. Multiple seasons are combined with exponential decay weights. λ is chosen by time-ordered CV.
- **Baseline:** plain ridge RAPM (zero prior), and raw on/off.
- **Validation:** **out-of-sample lineup prediction**. Predict the margin of next-season stints from this season's ratings, and score RMSE weighted by possessions. Every improvement must beat the baseline on this.
- **Limitation:** collinear players (pairs who always share the floor) keep wide intervals. We report posterior-like standard errors from the ridge, using a Bayesian-ridge equivalent.

## 5.4 Similarity engine

- **Space:** the weighted feature space from §5.2 (and the embedding space, once validated). The user can re-weight groups (for example, "offence only").
- **Metric:** cosine and weighted Euclidean are compared. kNN uses an exact search because n is small.
- **Season adjustment:** each player-season is a point. Career similarity is aggregated with minutes-weighted alignment by age (Dynamic Time Warping over age-indexed vectors is an experiment).
- **Explanations:** the distance broken down by feature group (`group_contributions`). The three most similar and three most different features come out as signed z-score gaps, for example "Both shoot 42% of FGA above the break; White deflects 1.8/100 more."
- **Retrieval evaluation (proxy ground truth):**
  1. *Self-retrieval:* a player's season *t+1* should be among the top-k neighbours of their season *t*. We report recall@5 and recall@10.
  2. *Comparables utility:* the average next-season change of the k neighbours should predict the query player's actual next-season change better than an age-only baseline. This links similarity to projection.
  3. *Archetype consistency:* the share of neighbours that have the same main archetype.

## 5.5 Development forecasting (1–5 seasons)

- **Targets:** for each horizon *h* ∈ {1..5}: (a) SWISH-RAPM, (b) minutes played, (c) P(in league). Value-over-replacement is *derived* from these.
- **Baselines:** (1) persistence. (2) **Marcel-style**: a 5/4/3 weighted three-year average, regressed to the mean by minutes, plus an age adjustment. This is the standard bar to clear.
- **Models:**
  - XGBoost with a **quantile objective** (p10/p50/p90) on lagged features, age, age², archetype memberships and the comparables' change.
  - A **hierarchical age curve**: a mixed model with random intercepts and slopes for each player around archetype-specific aging curves. statsmodels MixedLM is the start, and PyMC is optional.
  - A **comparables forecast**: the k-NN neighbours' realised trajectories, which gives a non-parametric predictive distribution.
  - A **survival model** for staying in the league (Cox PH or discrete-time logistic hazard). This fixes **survivorship bias**: players who leave the league have no *t+h* target, and they aren't missing at random.
  - **Stacking:** a simple weighted blend fitted on validation seasons.
- **Metrics:** MAE/RMSE of p50, **CRPS**, interval coverage (the p10–p90 interval should contain ~80%), and PIT histograms. Results are reported by age bucket and by minutes bucket.
- **Error analysis:** the biggest misses, split by injuries (where reported), role changes (trades) and rookies (who have no history, so they fall back to a draft-slot prior).

## 5.6 Valuation

All dollar values are in **cap-percentage terms**, so values are comparable across seasons as the cap grows. They are converted to dollars for display using the season's cap.

1. **Current basketball value:** wins above replacement = (RAPM − replacement level) × projected minutes / scale. Replacement level is estimated empirically from minimum-contract and two-way players.
2. **Long-term potential:** the discounted sum of the projected WAR distribution over the next 5 seasons. A discount rate is a user assumption that depends on timeline (higher for contenders).
3. **Contract value (surplus):** Σ over contract years of (market value of projected WAR − cap hit). **The market $/WAR curve** is fitted on *open-market* signings only (veteran free agents, no rookie scale or minimums), with isotonic or spline regression of first-year cap % on projected WAR. The max contract creates a ceiling, and we model it as censoring.
4. **Trade asset value:** the surplus distribution plus option value (team options, an expiring contract's cap space value for teams with room), minus a risk penalty from the interval width. This is computed against a reference team. It isn't one universal number.
5. **Team-specific fit:** the change in that team's projected net rating from inserting the player into its rotation (§5.8). Diminishing returns on overlapping archetypes are learned from the lineup-level data (are two high-usage creators sub-additive?). They aren't asserted.
6. **Draft pick value:** P(pick slot | the original team's simulated record, lottery odds, protections) × an empirical **value-by-slot curve** (WAR over the first 4 years plus rookie-scale surplus, fitted with monotone smoothing on historical drafts). The result is a distribution, not one number.

## 5.7 Undervaluation score

Two separate, interpretable scores:

- **Basketball undervaluation:** the residual between SWISH-RAPM-based value and a **"conventional value" model**, a regression of value on the stats people notice (PPG, RPG, APG, team record, All-Star history). A big positive residual means the player contributes more than box-score reputation suggests. We break the score into per-feature parts with SHAP.
- **Contract surplus:** from §5.6.3.

The UI shows both scores together, with the age and contract context. Each score lists its top three drivers.

## 5.8 Team strength and season simulation

- **Team rating:** the minutes-weighted sum of player offence and defence ratings over a projected rotation, plus a calibration regression to team net rating (intercept and slope fitted on past seasons). This captures the systematic shrinkage. Rotation minutes come from a minutes model (last season's minutes share, depth-chart rank, health).
- **Validation (backtest from 2012 on):** predict each team's season net rating from preseason projections using only data available then. Compare RMSE with baselines of (a) last season's net rating regressed 1/3 to the mean and (b) a Vegas-like baseline, if a permitted source exists.
- **Game model:** margin ~ Normal(home court + rating_A − rating_B, σ), with σ fitted historically (~12 points). Game win probabilities are checked with a **reliability diagram and Brier score**.
- **Season Monte Carlo:** 10k iterations. Each iteration draws player ratings from their predictive distributions (so rating uncertainty propagates), applies the real schedule and simulates the play-in and playoffs (best-of-seven series).
- **Calibration of playoff/title probabilities:** Brier score and log loss over 2012–2025 backtests, compared with a "last season's seed" baseline. **We publish these numbers. We won't claim championship-prediction accuracy beyond what they support.** With only about 14 seasons of title outcomes, the evaluation is low-powered, and the UI says so.

## 5.9 Multi-season franchise simulation (3/5/10 years)

Each simulated season-step does: aging and development draws (§5.5) → contract expiry and options → **explicit policy modules** for the free-agent market, re-signings, the draft (lottery plus value-by-slot draws) and AI-team trades → the season sim.

- Policies are **labelled assumptions**, and the user can configure them. They are not presented as forecasts.
- Uncertainty grows with the horizon. Year-10 outputs are shown as wide fan charts with a "highly speculative" stamp. That's a design requirement, not decoration.
- Validation: on historical starting points (for example from 2014 and 2016), check that the realised outcomes fall within the simulated distribution's 80% bands about as often as they should. This is a coverage test, not a point-accuracy test.

## 5.10 Trade evaluation, discovery and optimisation

- **Rules engine first:** a pure function, `check_trade(trade, season, date) -> RuleReport`. It covers salary matching by post-trade apron tier (season-indexed bands from the CBA and league memo), aggregation limits, second-apron restrictions (no aggregation, no taking back more salary, no cash, limits on trading picks in later years), roster minimum and maximum including two-ways, trade eligibility dates for newly signed and re-signed players, the Stepien rule and the 7-year pick window, and the poison-pill treatment for recently extended rookies. **There is a unit test per rule**, plus a regression suite of real trades that went through (all must pass) and well-known illegal constructions (all must fail).
- **Evaluation:** for each team, the change in value distributions (§5.6) under that team's timeline weights. The output keeps "legal" separate from "good".
- **Discovery:** candidate targets = players who fill the team's measured weaknesses (archetype or skill gaps against contender profiles) with positive surplus, filtered by user constraints.
- **Optimisation (OR-Tools CP-SAT):**
  - Decision variables: a boolean for each available asset on each side.
  - Hard constraints: the linearised salary-matching bands (piecewise, using indicator booleans, with salaries in integer thousands), roster counts, untouchables, apron restrictions.
  - Objectives: maximise our value change subject to the counterparty's value change ≥ τ (an acceptance threshold). We trace a **Pareto front** with the ε-constraint method over (our value, their value, salary flexibility).
  - **Every solution goes through the full rules engine** before it's shown as "legal". The CP-SAT model is only a search approximation.
- **Acceptance modelling (optional, Phase 4b):** a logistic model of whether historical trades happened, as a function of both sides' value changes. It's weakly identified, because we only see trades that happened, so we treat it as a research item.

## 5.11 Historical trade backtesting

- **Dataset:** trades from 2012 on, taken from the transactions table. Each is evaluated **as of its transaction date**, with point-in-time features, contracts and projections.
- **Realised outcome:** each side's realised WAR plus surplus over the next 1/3/5 seasons from the assets received, including what picks turned into.
- **Questions → metrics:**
  - Did it pick the winning side? Hit rate on trades where the realised value change is clearly non-zero, plus Spearman ρ between predicted and realised value change.
  - Were valuations calibrated? Bin predicted value changes and compare them with the realised mean.
  - Age and contract risk: split errors by age and by years remaining.
- **Baselines:** "the team that got the best player wins", and the change in last-season BPM-equivalent.
- **Look-ahead guard:** a test runs every backtest feature query through an `as_of` checker and fails the build on any leak.

## 5.12 AI General Manager (Phase 6)

- An LLM with tool use. Its tools mirror the API: `get_roster`, `get_player_profile`, `find_similar`, `find_undervalued`, `evaluate_trade`, `search_trades`, `check_cba`, `run_simulation`, `compare_scenarios`.
- **Grounding validator:** before an answer is returned, every numeric token is matched to a value in that turn's tool results, and every player name to an ID returned by a tool. Anything that fails is rewritten or removed.
- **Answer format:** a recommendation, the evidence (tool outputs with each number's type), model confidence (the interval widths) and limitations.
- **Evaluation:** a fixed set of ~100 GM questions with checkable answers (for example "who has the most cap space"). We measure factual accuracy, grounding failure rate and tool-call efficiency.
