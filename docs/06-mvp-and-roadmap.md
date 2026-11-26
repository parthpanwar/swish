# 6. MVP Definition and Phased Roadmap

## 6.1 MVP: "a real scout's notebook for one season"

The MVP proves the hardest claims (reliable data, a validated model, a legal trade check) end to end, on narrow scope.

**In scope**

| Area | MVP deliverable |
|---|---|
| Data | NBA Stats season and game-level data for 2010-11 → 2026-27 (to date). SportsDataverse play-by-play backfill. Player and franchise crosswalks. `metric_coverage` filled in. Curated 2026-27 contracts and pick ledger, each row with a citation. CBA parameters for 2023 onward. |
| Player DNA | Profiles (season and career). GMM archetypes with a stability report. Similarity with explanations and a retrieval evaluation. SWISH-RAPM. One- and three-year projections with intervals that beat the Marcel baseline. |
| Trade Lab | A two-team trade builder. A full CBA legality report for the current season. Each side's value change with intervals. |
| Front Office | Roster and payroll sheet with tax and apron position. A single-season Monte Carlo (wins, playoff and title probabilities) for any roster. |
| Web | Loading swish. Player scouting card. Comparison board. Archetype map. Two-team trade desk. Franchise roster sheet. |
| Research | Model cards for archetypes, similarity, RAPM and projections, with honest metrics. |

**Out of scope for the MVP:** the CP-SAT optimiser, three-team trades, free-agency simulation, multi-season simulation, the AI GM, historical trade backtesting (built in Phase 4) and the draft prospect model.

**MVP success criteria**
1. A clean rebuild from raw payloads reproduces the database exactly (same row content hashes).
2. Projection CRPS beats Marcel on the 2024-25 and 2025-26 test seasons, and 80% interval coverage is between 75% and 85%.
3. The CBA engine passes the regression suite of real 2023–2026 trades.
4. Each number in the UI shows its type (observed, predicted, simulated or assumed).

## 6.2 Phased roadmap

| Phase | Scope | Exit criteria (definition of done) |
|---|---|---|
| **1. Research and architecture** *(now)* | These docs. Source terms review (§2.4). Coverage probe. Repo skeleton, Docker Compose, CI. Alembic migration for `ref` and `raw_meta`. HTTP client, rate limiter and raw store, with tests. | Every source marked Approved or Rejected with its evidence. `metric_coverage` filled for NBA Stats. CI green. |
| **2. Data infrastructure** | NBA Stats adapters (§4.6). SportsDataverse play-by-play loader. Identity resolution and review queue. Core `stats` tables. Curated contracts and picks with validators. `cba_seasons`. Dagster assets and the daily schedule. Data-health page. | Full backfill for 2010–2026. All data-quality checks green or explained. Points reconcile in ≥ 99.9% of games. Zero unresolved player IDs among rotation players. |
| **3. Player DNA** | Feature sets v1. Archetypes. RAPM. Similarity. Undervaluation. Projections. Embeddings (3b). | Model cards complete. Each model beats its baseline on the held-out seasons. API endpoints and the card, comparison and archetype map UIs. |
| **4. Trade Lab** | Valuation (§5.6). CBA engine (§5.10). Evaluator. Discovery. CP-SAT optimiser. Backtesting (§5.11). | Rules regression suite passes. Every optimiser output passes the full rules engine. Backtest report published, including where the model loses to its baselines. |
| **5. Front Office** | Payroll and exceptions engine. Rotation manager. Draft and lottery sim. Free-agent market model. Multi-season Monte Carlo. Scenario comparison. | Simulation coverage tests pass on historical starting points. A 10-season, 10k-iteration run finishes in under 60 s. |
| **6. AI General Manager** | Tool schemas. Agent loop. Grounding validator. Notebook-style UI. Evaluation set. | Grounding failure rate < 1% on the evaluation set. Each answer cites tool outputs. |
| **7. Product polish** | Full "Volt Grid" UI. Performance. Accessibility. Deployment. Docs. | Lighthouse ≥ 90 on performance and accessibility. Deployed. Public methodology pages. |

## 6.3 Phase 1 and 2 task breakdown (to start after approval)

1. `git init`, create the monorepo skeleton (doc 07), `pyproject.toml` with `uv`, pre-commit (ruff, mypy), and GitHub Actions CI (lint, type check, unit tests, migration check).
2. `docker-compose.yml`: postgres:16, redis:7, dagster webserver and daemon.
3. `swish.config` (pydantic-settings) and `swish.db` (engine, session, Alembic env).
4. Migrations: `ref.*` and `raw_meta.*`.
5. `swish.ingest.http`: rate limiter (Redis token bucket), retries, circuit breaker, block detection, with tests against a mocked server.
6. `swish.ingest.rawstore`: content-addressed, write-once store, with tests.
7. `swish.ingest.sources.nba_stats`: the coverage probe first, then `commonallplayers` → `ref.players`.
8. `docs/sources/*.md`, with terms review records (needs the project owner's sign-off).
9. Then on to Phase 2: season endpoints, play-by-play backfill, identity resolution, stats migrations, data-quality suite, curated contracts and picks, CBA params, Dagster assets.
