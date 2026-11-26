# Model card: Player archetypes (`gmm_full_k7_v1`)

**Status:** `production` (promoted 2026-11-26). The labels were drafted by Claude from the centroid profiles below and **approved by the owner** in chat on 2026-11-26. `ml.models.model_id = 1`.

**Promotion basis:** archetypes are unsupervised, so there is no baseline to beat in the supervised sense. Promotion rested on:
1. The stability bar: median bootstrap ARI ≥ 0.6. Met, at 0.658.
2. Held-out behaviour: 2024-25 and 2025-26 are assigned about as confidently as training (mean max membership 0.829 vs 0.843), and archetype shares stay close to training.
3. Year-over-year changes track real feature change (82% retention when features are stable, 64% when they move).
4. Owner approval of the labels.

## Target

Unsupervised. Each qualified player-season gets a **soft membership** over 7 playing-style archetypes: the probability that their style profile belongs to each Gaussian mixture component. Memberships above 0.05 are stored in `ml.player_archetypes` (1.74 per player-season on average, at most 5).

## Features

Feature set **`player_season_v1`** (`src/swish/features/player_season.py`, table `features.player_season_features`). The 25 clustering features fall into six groups:

| Group | Features |
|---|---|
| Scoring | points/100 poss, TS% (EB-shrunk), FTA/FGA, 3PA/FGA, usage % |
| Shot diet | shares of zone FGA: restricted area, paint (non-RA), mid-range, corner 3, above-the-break 3 |
| Creation | assist %, potential assists/100, drives/100, time of possession / minutes, pull-up FGA share, catch-and-shoot FGA share |
| Ball security | TOV %, AST/TOV (log) |
| Rebounding | OREB %, DREB % |
| Defence | steals, blocks, fouls per 100; rim shots defended/100; opponent rim FG% (EB-shrunk) |

How the features are prepared:

- **Era-adjusted:** each feature becomes a within-season z-score against qualified players (at least 500 minutes).
- **Shrinkage:** TS% and rim FG% are shrunk to the season's league rate with beta-binomial priors. Prior strengths (k = 136 TS attempts; k = 63 rim attempts) were fitted on seasons up to 2023-24 only.
- **Equal group weight:** each group carries equal total weight (1/√n per feature).
- **Excluded from clustering:**
  - Age, height and weight are context only.
  - Hustle stats (deflections, contests) are left out: they start in 2016-17 and would shrink the population.
  - Assisted-shot rates need play-by-play, which is still being loaded. Planned for v2.

## Population and split

- **Population:** qualified (≥ 500 minutes), full-tier (tracking available) regular-season player-seasons, 2013-14 onward.
- **Training:** 2013-14 to 2023-24, 3,925 player-seasons.
- **Held-out test:** 2024-25 and 2025-26. These seasons are assigned only, never fitted.
- **Season in progress (2026-27):** assigned only. It's a partial season (about 16 games), so its assignments are noisy.
- **Pre-2013 seasons:** not assigned. They have no tracking data; a box-only tier is planned.

## Pipeline

1. Weighted z-scores.
2. PCA to 90% of variance (10 components, 91.7%).
3. Gaussian mixture, full covariance, `n_init = 4`, `reg_covar = 1e-4`, seed 20261126.

## Model selection (`research/reports/archetypes_k_*.json`)

**Rule:** the lowest BIC among K ∈ [6, 20] whose median adjusted Rand index (ARI) across bootstrap refits is **≥ 0.6**. The ARI compares each refit with the reference fit on the full training set.

**Results:**
- **K = 7 is the only stable K:** median ARI **0.658** over 100 bootstraps (10th percentile 0.505).
- **K = 6:** 0.513.
- **K = 8:** 0.432.
- **K = 9 to 20:** all between 0.28 and 0.47.
- **BIC:** rises past K = 6, so it doesn't support finer splits either.

The silhouette is low (0.10). Player styles form a continuum, not separated islands, which is why the output is soft membership.

**Method comparison at K = 7 (same space):**

| Method | Silhouette | Davies–Bouldin |
|---|---|---|
| GMM (full) | 0.102 | 2.00 |
| K-Means | **0.147** | **1.75** |
| Ward | 0.103 | 1.95 |

K-Means separates hard clusters better. The GMM is kept because the blueprint asks for soft memberships: players are blends, and 4% of player-seasons have no archetype above 0.5. This trade-off is a judgment call, recorded here.

## Metrics

| Metric | Train | Test (2024-25, 2025-26) |
|---|---|---|
| Mean max membership | 0.843 | 0.829 |
| Avg log-likelihood | −7.43 | −7.89 |

The lower test log-likelihood signals some league drift since training. Archetype shares on test stay within 2.4 points of training, except Low-Usage Defensive Forward, which rises 4.1 points (15.0% to 19.1%).

**Temporal stability** (the same player in consecutive qualified seasons):
- **Overall:** 72.8% keep their main archetype (2,866 training pairs).
- **When their features barely changed** (smallest half of changes): 81.9%.
- **When their features changed most** (largest half): 63.6%.

So switches track real changes in how players play, not cluster noise. Year-by-year retention is 70–77% for every pair from 2013-14 → 2014-15 through 2023-24 → 2024-25, and 69.3% for 2024-25 → 2025-26 (held-out). The 2025-26 → 2026-27 figure (42.7%) compares against a 16-game partial season and isn't meaningful yet.

## Archetypes (approved labels)

Shares are of training player-seasons. The full centroids and exemplars are in `ml.archetype_definitions`, and the label justifications in `src/swish/models/archetypes/labels_gmm_full_k7_v1.yaml`.

| # | Proposed label | Share | Defining centroid z-scores | Exemplars (train / held-out) |
|---|---|---|---|---|
| 6 | Primary Creator | 14% | drives +1.53, ball share +1.52, AST% +1.49, usage +1.32 | Harden, Westbrook, Dončić / Gilgeous-Alexander, DeRozan |
| 4 | Pass-First Guard | 13% | AST/TOV +1.15, potential AST +1.13, ball share +1.09; pts/100 −0.65 | Tyus Jones, Delon Wright, Prigioni / Tre Jones, Simmons |
| 0 | Off-Ball Scoring Wing | 19% | pull-up +0.58, mid +0.40, ab3 +0.40; OREB −0.61, rim defence −0.62 | Redick, Hardaway Jr., Ellington / Klay Thompson, Seth Curry |
| 3 | Spot-Up Corner Shooter | 14% | corner 3 +1.40, catch-and-shoot +1.31, 3PA rate +1.21; usage −0.70 | P.J. Tucker, Novak, James Jones / Hauser, Duncan Robinson |
| 1 | Low-Usage Defensive Forward | 15% | pull-up −0.77, mid −0.70, ball share −0.61; catch-and-shoot +0.50 | Tony Allen, Roberson, Derrick Jones Jr. / Ausar Thompson |
| 2 | Two-Way Scoring Big | 14% | DREB +1.09, rim defended +1.08, blocks +0.87; usage +0.49, mid +0.64 | Embiid, Giannis, Porziņģis / Wembanyama, Jokić |
| 5 | Rim-Running Center | 11% | OREB +1.97, rim share +1.93, blocks +1.51; 3PA rate −1.57 | Gobert, DeAndre Jordan, Chandler / Mitchell Robinson, Powell |

## Error analysis and interpretability

- **Interpretability:**
  - Every archetype is described by its centroid (mean z of its main members), so labels can be checked against numbers.
  - Each player's memberships sum to about 1; the second-highest membership shows how a player blends into a neighbouring archetype.
- **Known overlaps:**
  - Off-Ball Scoring Wing is the largest and broadest group (19%). It mixes high-volume scorers with low-usage shooters who shoot above the break rather than from the corners.
  - Two-Way Scoring Big groups very different engines: Jokić's passing and Embiid's scoring.
  - With K = 7, the model can't split these further stably. Finer, *nested* labels (sub-archetypes within a component) are a v2 idea, to be judged by the same stability bar.
- **Stored-value rounding:** a refit with the same seed reproduces the stored main archetype for 4,752 of 4,753 player-seasons. The one difference comes from rounding memberships to four decimals at a near-tie.

## Limitations

- **Coverage:** pre-2013 seasons and players under 500 minutes get no archetype yet.
- **Single label:** a player-season is one point, so mid-season role changes and trades are averaged.
- **Bias:** tracking-based creation features favour players with the ball. Defence is measured mostly near the rim. Perimeter defence (on-ball, switching) is poorly captured until matchup data is added as a feature (v2).
- **Labels:** these are human judgments over the centroids (drafted by Claude, approved by the owner). They're never used as inputs.

## Reproducibility

- **Command:** `uv run swish features build && uv run swish ml archetypes --k 7 --train-through 2023 --seed 20261126`.
- **K selection:** `uv run python research/experiments/archetypes_k_selection.py --boot 100 --kmin 6 --kmax 9` for the confirmation, and `--boot 20 --kmin 6 --kmax 20` for the screen.
- **Run record:** `ml.models` row 1 holds the parameters, seed, feature-set version, code version and all metrics above. These records stand in for MLflow (see `docs/models/README.md`).
