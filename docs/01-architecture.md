# 1. Technical Architecture

## 1.1 System overview

```
                         ┌────────────────────────────────────────────┐
                         │                Next.js web                 │
                         │  Player DNA · Trade Lab · Front Office · GM │
                         └───────────────────────┬────────────────────┘
                                                 │ REST/JSON (typed with OpenAPI → TS client)
                         ┌───────────────────────▼────────────────────┐
                         │                FastAPI gateway             │
                         │  /players /dna /trades /cba /franchise /gm │
                         └──┬──────────┬──────────┬──────────┬────────┘
                            │          │          │          │
                 ┌──────────▼──┐ ┌─────▼─────┐ ┌──▼───────┐ ┌▼──────────────┐
                 │ DNA service │ │ Trade svc │ │ Sim svc  │ │ GM agent      │
                 │ (inference) │ │ + CP-SAT  │ │ (Monte   │ │ (LLM tool-use │
                 │             │ │ optimizer │ │  Carlo)  │ │  over the     │
                 └──────┬──────┘ └─────┬─────┘ └────┬─────┘ │  other svcs)  │
                        │              │            │       └───────┬───────┘
                        │        ┌─────▼────────────▼──┐            │
                        │        │  CBA rules engine   │◄───────────┘
                        │        │  (pure, versioned   │
                        │        │   by season)        │
                        │        └─────────┬───────────┘
                ┌───────▼──────────────────▼─────────────────────────────┐
                │                       PostgreSQL                        │
                │ ref · raw_meta · stats · finance · assets · features ·  │
                │ ml · sim                                                │
                └───────▲──────────────────────────────▲─────────────────┘
                        │                              │
            ┌───────────┴───────────┐       ┌──────────┴────────────┐
            │  ETL / orchestration  │       │  Model registry       │
            │  (Dagster assets,     │       │  (MLflow: params,     │
            │   season partitions)  │       │   metrics, artifacts) │
            └───────────▲───────────┘       └──────────▲────────────┘
                        │                              │
            ┌───────────┴───────────┐       ┌──────────┴────────────┐
            │ Source adapters       │       │ research/ (notebooks, │
            │ nba_api · sportsdata- │       │ experiments, reports) │
            │ verse · pbpstats ·    │       │ never imported by     │
            │ curated CSV/YAML      │       │ production code       │
            └───────────▲───────────┘       └───────────────────────┘
                        │
            ┌───────────┴───────────┐
            │ Raw store (immutable, │
            │ content-addressed     │
            │ gzip JSON / Parquet)  │
            └───────────────────────┘
```

## 1.2 Layers and responsibilities

| Layer | Responsibility | Key rule |
|---|---|---|
| **Raw store** | Byte-exact source responses on local disk, or S3-compatible storage in deployment. The key is `source/endpoint/partition/sha256.json.gz`. | Write-once. Never edited. We keep it only where the source's terms allow caching. |
| **Raw metadata** (`raw_meta`) | Ingestion runs, the request fingerprint for each response, HTTP status, schema hash, row counts. | Every downstream row can be traced back to a run and a payload. |
| **Staging** | Source-shaped tables after parsing and type coercion. | One staging table per source endpoint. No cross-source joins happen here. |
| **Core** (`ref`, `stats`, `finance`, `assets`) | Normalised, provider-agnostic entities keyed by SWISH IDs. | Facts carry provenance columns. Facts that change over time are point-in-time. |
| **Features** (`features`) | Versioned feature sets for each player-season and team-season, computed by deterministic code. | Each feature set has a `feature_set_version`. Models record the version they trained on. |
| **ML** (`ml`) | Model registry mirror, predictions with intervals, archetype memberships, similarity neighbours. | Each prediction row stores `model_version`, `as_of_date` and its interval. |
| **Simulation** (`sim`) | Scenario definitions, run parameters, aggregated outcome distributions. | We store scenario inputs and seeds, so any run can be reproduced. |
| **Services** | Inference, trade evaluation, optimisation, simulation, CBA checks. | Stateless. They read from Postgres and cache in Redis. |
| **Agent** | An LLM that plans and calls service tools, then writes the answer. | Any number in the answer must appear in a tool result. A validator enforces this. |
| **Web** | The "Volt Grid" UI (docs/08). | It shows each number's type: observed, predicted, simulated or assumed. |

## 1.3 Technology decisions

| Concern | Choice | Why |
|---|---|---|
| Language (data/ML/API) | Python 3.12, managed with `uv` | Fast, reproducible lockfile. A single toolchain covers ETL, ML and the API. |
| DB | PostgreSQL 16 | Specified. Gives us range types (`daterange`) and exclusion constraints for point-in-time validity. |
| ORM / migrations | SQLAlchemy 2.0 + Alembic | Typed models, and the schema is versioned in git. |
| Dataframe validation | Pandera | Declarative schema checks at every staging step. Failures block the load. |
| Orchestration | Dagster | Software-defined assets with **season partitions** fit "backfill 2010–2026, then refresh the current season daily". It also gives lineage and run history for free. The CLI jobs work on their own, so Dagster only wraps them. |
| Experiment tracking | MLflow (local file backend at first) | Params, metrics and artifacts for each run. Models are promoted to production by alias. |
| ML | scikit-learn, XGBoost, PyTorch (embeddings), SciPy, statsmodels | As specified. PyMC is an optional extra for hierarchical aging, decided in Phase 3. |
| Optimisation | OR-Tools CP-SAT | Integer decisions on which assets to include, with piecewise salary-matching constraints. |
| API | FastAPI + Pydantic v2 | The OpenAPI schema generates the TypeScript client for the web app. |
| Cache | Redis | Caches similarity queries, trade evaluations and simulation summaries, keyed by input hash and model version. |
| Web | Next.js (App Router), TypeScript, Tailwind, Recharts plus D3 for custom court and archetype maps | As specified. |
| Infra | Docker Compose for local dev (postgres, redis, api, web, dagster). GitHub Actions for CI. | |

## 1.4 Cross-cutting design rules

1. **Season-versioned rules.** CBA parameters (cap, tax, aprons, exception amounts, salary-matching bands) live in `cba/params/<season>.yaml`. Rule *logic* is versioned by CBA (`cba_2017`, `cba_2023`). Every rule check takes a `season` and a `date`, because trade eligibility and conveyance depend on the date.
2. **Uncertainty everywhere.** Predictive APIs return `{p10, p50, p90}` or full samples, never one bare number.
3. **Production code never imports research code.** A notebook result becomes production only after it is ported into `src/swish/models/<name>/` with tests and a registered MLflow version.
4. **Idempotent jobs.** Each ingestion or transform job is keyed by `(source, endpoint, partition)`. Re-running it produces the same result.
5. **Configuration through the environment.** `pydantic-settings` reads `SWISH_*` variables. Secrets never go into git.

## 1.5 Request flow example: "Evaluate this trade"

1. The web app sends `POST /trades/evaluate` with assets for each team, a `season` and a `date`.
2. The **CBA engine** checks salary matching for each team at its post-trade apron tier, plus roster counts, trade eligibility dates, aggregation and apron restrictions, and pick rules (Stepien rule, seven-year window). It returns `legal: bool` and a list of every rule it checked, each with a pass/fail result and the numbers behind it.
3. The **valuation service** loads each asset's value distributions (current value, projected value, contract surplus, pick value).
4. The **fit model** recomputes each team's projected rotation and net rating with and without the trade.
5. The **sim service** (optional, async) runs N seasons for both rosters and returns the change in the playoff and title probability distributions.
6. The response gives the rule results, the value change for each side with intervals, a fit breakdown and the assumptions used.
