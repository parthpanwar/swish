# 7. Initial Repository Structure

A monorepo: one Python package (`swish`) serves ETL, models and the API, and a Next.js app serves the web. Research lives apart and production code never imports it.

```
swish/
├── README.md
├── pyproject.toml                # uv-managed; extras: [ml], [api], [dev]
├── uv.lock
├── docker-compose.yml            # postgres, redis, api, web, dagster
├── .env.example                  # SWISH_DATABASE_URL, SWISH_REDIS_URL, SWISH_RAW_STORE, ...
├── .github/workflows/
│   ├── ci.yml                    # ruff, mypy, pytest, alembic check, web lint/build
│   └── nightly-ingest.yml        # optional; real ingestion runs on a permitted host, not CI
│
├── docs/
│   ├── 01-architecture.md … 08-design-system.md
│   ├── sources/                  # one terms-review record per source (status: approved|rejected)
│   ├── models/                   # model cards
│   └── adr/                      # architecture decision records
│
├── src/swish/
│   ├── config.py                 # pydantic-settings
│   ├── db/
│   │   ├── engine.py
│   │   ├── models/               # SQLAlchemy models, per schema: ref.py, stats.py, finance.py ...
│   │   └── migrations/           # Alembic
│   ├── ingest/
│   │   ├── http.py               # rate limiter, retries, circuit breaker, block detection
│   │   ├── rawstore.py           # content-addressed write-once store
│   │   ├── framework.py          # SourceAdapter protocol, run recorder
│   │   └── sources/
│   │       ├── nba_stats/        # one module per endpoint family + pandera schemas
│   │       ├── sportsdataverse/
│   │       ├── pbpstats_local/   # possession/stint builder over stored PBP
│   │       └── curated/          # contracts, picks, cba params loaders
│   ├── identity/                 # player/team resolution ladder, review queue
│   ├── quality/                  # reconciliation & cross-source checks
│   ├── transforms/               # staging -> core
│   ├── features/                 # versioned feature builders (as_of aware)
│   ├── cba/
│   │   ├── params/2023.yaml …    # season parameters with source_url per value
│   │   ├── rules/cba_2023/       # salary_matching.py, aprons.py, eligibility.py, picks.py, roster.py
│   │   └── engine.py             # check_trade(trade, season, date) -> RuleReport
│   ├── models/                   # PRODUCTION inference code only
│   │   ├── rapm/  archetypes/  similarity/  projection/  valuation/  team_strength/
│   ├── trade/                    # evaluator, discovery, optimizer (OR-Tools)
│   ├── sim/                      # season & multi-season Monte Carlo, policies
│   ├── agent/                    # tool schemas, LLM loop, grounding validator
│   ├── api/                      # FastAPI app, routers per domain
│   ├── orchestration/            # Dagster definitions (assets, schedules, partitions)
│   └── cli.py                    # `swish ingest|transform|train|sim ...` (Typer)
│
├── research/                     # NOT imported by src/
│   ├── notebooks/
│   ├── experiments/              # scripted experiments logging to MLflow
│   └── reports/                  # rendered findings that feed model cards
│
├── data/                         # gitignored except curated/
│   ├── raw/                      # rawstore root (local dev)
│   └── curated/                  # committed: contracts/, picks/, transactions/ (with source_url)
│
├── tests/
│   ├── unit/                     # mirrors src/swish
│   ├── integration/              # dockerized postgres
│   ├── fixtures/                 # small recorded payloads (permitted sources only)
│   └── cba_regression/           # real trades that must pass, illegal ones that must fail
│
└── apps/web/                     # Next.js + TS + Tailwind
    ├── app/                      # routes: /, /dna, /dna/[player], /trade-lab, /front-office, /gm
    ├── components/
    │   ├── paper/                # PaperSheet, TornEdge, Tape, Stamp, StickyNote, Polaroid
    │   ├── data/                 # StatTable, FanChart, ShotChart, ArchetypeMap, ValueBar
    │   └── loader/               # SwishLoader (canvas net physics)
    ├── lib/api/                  # generated from FastAPI OpenAPI
    └── styles/tokens.css
```

## Conventions

- **Branching:** trunk-based, with short feature branches. Conventional commits.
- **Tests:** a new rule, adapter or model doesn't merge without tests. CBA rules need both a passing and a failing example.
- **ADRs:** any choice that's hard to reverse (Dagster, our own RAPM over EPM, how contracts are sourced) gets an ADR in `docs/adr/`.
- **Data in git:** only curated, cited files and small test fixtures. Raw payloads are never committed.
