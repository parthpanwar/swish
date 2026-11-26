# Model cards

One card per model, with the fields from `docs/05-ml-research-plan.md`: target, baseline, features, split, metrics, error analysis, interpretability, limitations and reproducibility. A model stays `candidate` in `ml.models.status` until its card is complete, it beats its baseline on the held-out seasons (2024-25, 2025-26), and any human-written labels are approved.

| Model | Card | Status |
|---|---|---|
| Player archetypes (GMM, K = 7) | [archetypes.md](archetypes.md) | production; labels approved 2026-11-26 |
| SWISH-RAPM | [rapm.md](rapm.md) | production; beats league average, on/off and plain RAPM on both test seasons |
| Player similarity (weighted Euclidean) | [similarity.md](similarity.md) | production; beats the age baseline on test, served on player pages |
| Basketball undervaluation | [undervaluation.md](undervaluation.md) | production; +0.11 R² for value 3 seasons ahead on test |
| Projections v1 (stack) | [projections.md](projections.md) | partial: minutes and P(in league) beat baselines on test; the rating ties Marcel (MVP criterion not met yet) |

## Run tracking (deviation from the blueprint)

The blueprint names MLflow. SWISH currently records every fitted model in **`ml.models`**: name, version, parameters, seed, feature-set version, training cutoff, code version (git commit) and metrics, with outputs in the `ml.*` tables. Experiments write JSON reports to `research/reports/`. This covers reproducibility without adding MLflow's server and dependencies. MLflow can be added later if experiment volume calls for it.
