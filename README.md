# SWISH

An NBA decision-intelligence platform built from three connected engines:

| Engine | Question it answers |
|---|---|
| **Player DNA** | Who is this player, who do they play like, what are they worth on the court, and where are they heading? |
| **Trade Lab** | Is this trade legal under the CBA, who wins it, and what better packages exist? |
| **Front Office** | What does this franchise look like over 3, 5 and 10 seasons under a given strategy? |

An **AI General Manager** sits on top. It answers questions only through typed tools that query the database, the models and the simulator. It never answers from its own memory.

> **Status:** Phase 2 in progress. Loaded: 5,200 players with draft slots, 30 franchises with team eras, current rosters for all 30 teams, and **2010-11 → 2026-27** games, team/player game logs, season box and advanced stats, plus tracking (2013-14 →), hustle and shot zones. Cap parameters 2023-24 → 2026-27 and rookie scales 2024-2026 are loaded with a citation per value. The contract ledger covers **Brooklyn, Minnesota and Denver** (46 cited contracts). A labelled assumption layer estimates the salaries that public reports leave out, and payroll output marks every figure as observed, assumed or missing. All blocking data-quality checks pass.

## Quick start

```bash
./scripts/setup-dev.sh                      # uv env (outside iCloud on macOS)
docker compose up -d postgres redis         # or any PostgreSQL 16 with btree_gist
cp .env.example .env                        # set SWISH_DATABASE_URL
uv run alembic upgrade head
uv run swish sources                        # terms-review status of each source
```

After `docs/sources/nba_stats.md` is set to `status: approved`:

```bash
uv run swish ingest players                       # NBA Stats persons -> ref.players
uv run swish ingest probe-coverage --first 1996   # ~500 requests, ~25 min at 2.5 s/request
uv run swish coverage                             # first/last season per metric family
uv run swish ingest seasons --first 2010          # games, logs, season box + advanced
uv run swish ingest tracking --first 2010         # tracking, hustle, shot zones
uv run swish quality                              # latest data-quality result per season
uv run swish ingest rosters                       # every team's current roster (dated snapshot)
uv run swish ingest draft                         # draft year/round/pick for every player
uv run swish curated load                         # cited cap parameters, rookie scale, contract ledger, estimates
uv run swish payroll --team BKN                   # observed vs assumed vs missing, with ranges
```

Tests: `uv run pytest`. DB tests run when `SWISH_TEST_DATABASE_URL` points at a disposable database.

## Blueprint

| # | Document | Contents |
|---|---|---|
| 1 | [Technical architecture](docs/01-architecture.md) | System layers, services, data flow, technology choices |
| 2 | [Data-source assessment](docs/02-data-sources.md) | Access, terms and licensing for each candidate source, and a decision on each |
| 3 | [Database schema and ERD](docs/03-database-schema.md) | PostgreSQL schemas, tables, point-in-time design, provenance |
| 4 | [Ingestion strategy](docs/04-ingestion-strategy.md) | Adapter contract, rate limiting, raw store, identity resolution, incremental loads |
| 5 | [ML research plan](docs/05-ml-research-plan.md) | Each model's target, baseline, features, validation, metrics and known risks |
| 6 | [MVP and roadmap](docs/06-mvp-and-roadmap.md) | MVP scope, phased plan, exit criteria for each phase |
| 7 | [Repository structure](docs/07-repo-structure.md) | Monorepo layout and conventions |
| 8 | [Design system](docs/08-design-system.md) | Collage-scrapbook visual language, the swish loader, rules for keeping data legible |

## Non-negotiables

1. **No fabricated data.** A value we don't have stays `NULL` and carries a coverage flag. Imputed values are labelled as imputed.
2. **Every number has a type.** It is either *observed* (from a source), *derived* (deterministic transform), *predicted* (model output with an interval), *simulated* (Monte Carlo distribution) or *assumed* (user input). The type follows the number to the UI.
3. **Point-in-time correctness.** Every backtest uses only information that existed on its evaluation date.
4. **CBA rules are separate from value judgements.** The rules engine decides whether a trade is *legal*. The models decide whether it is *good*. Neither one does the other's job.
5. **Ingest only what the source allows.** No bypassing auth, paywalls or bot protection.
