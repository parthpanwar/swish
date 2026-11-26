# Model card: Player similarity (`weighted_euclidean_v1`)

**Status:** `candidate`, `ml.models.model_id = 2`. It beats its baseline on the held-out seasons (below). It hasn't been promoted yet because nothing serves it in the UI.

## Target

For each qualified player-season (≥ 500 minutes, tracking tier, 2013-14 on), the 10 most similar player-seasons of **other** players from any season, with distances and explanations. Stored in `ml.player_similarity`.

## Features and space

- **Features:** feature set `player_season_v1`, the same 25 clustering features as the archetypes (`docs/models/archetypes.md`).
- **Scaling:** within-season z-scores (era-adjusted), each feature group weighted equally (1/√n per feature).
- **No PCA:** distances can then be split by feature group and by feature.
- **Comparing eras:** each player-season is one point. Since features are z-scored within their season, a 2026 player is compared with past players *relative to their own leagues*.

**Metric:** weighted Euclidean, chosen over cosine on validation self-retrieval (recall@10 0.890 vs 0.863).

**Explanations** (`explanation` jsonb):
- **Group shares:** each feature group's share of the squared distance.
- **Most alike / most different:** the three most alike and three most different features, as signed z-score gaps (neighbour minus player).

Example: Jokić 2024-25 → Jalen Johnson 2025-26 (rank 1), whose biggest difference is TS% (−2.2 SD).

## Evaluation (`research/reports/similarity_eval.json`)

- **Validation:** origins 2013-14 → 2022-23, each season t matched to t+1.
- **Test:** 2023-24 → 2024-25 and 2024-25 → 2025-26, reported once.

**1. Self-retrieval:** a player's own next season, ranked within the next season's pool.

| | Pairs | Recall@5 | Recall@10 | Median rank |
|---|---|---|---|---|
| Validation | 2,866 | 0.815 | 0.890 | 1 |
| **Test** | 579 | **0.815** | **0.886** | 1 |

**2. Comparables utility:** MAE of the predicted change in a player's next season.
- **Predictor:** a 50/50 blend of the mean change of 30 neighbours from earlier seasons and an age-bucket mean change. The neighbour count (30) and the blend were chosen on validation.
- **Baseline:** the age-only prediction.
- **Point-in-time:** both use seasons before t only.

| Next-season change in | Validation: blend / age-only | **Test: blend / age-only** |
|---|---|---|
| Points per 100 | 2.637 / 2.672 | **2.816 / 2.831** |
| TS% | 0.0254 / 0.0264 | **0.0241 / 0.0251** |
| Usage % | 0.0210 / 0.0213 | **0.0214 / 0.0218** |

Neighbours alone (no blend, k = 10) beat the age baseline only for TS%. Their value is as a correction on top of age, not a replacement for it.

**3. Archetype consistency:** 74.5% of a player-season's 10 nearest neighbours share its main archetype.

## Limitations

- **Coverage:** only qualified, tracking-era player-seasons. Players under 500 minutes and seasons before 2013 aren't searchable yet.
- **Style, not quality:** neighbours share a style, not a level. A role player can match a star with the same shot diet and creation profile. Impact (RAPM) isn't a similarity feature, by design. Filter by rating on top if needed.
- **Small gains:** the comparables gains over age alone are modest (about 1–4% lower MAE). They're useful as an input to projections (§5.5), not as a forecast on their own.
- **Weak defence coverage:** defence is mostly rim-related, so perimeter defenders look alike when they may not be.

## Reproducibility

- **Evaluation:** `uv run python research/experiments/similarity_eval.py`.
- **Storage:** `uv run swish ml similarity`, which reads the chosen metric from the report.
- **Run record:** `ml.models` row 2 holds the parameters, code version and the metrics above.
