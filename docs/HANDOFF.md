# SWISH: handoff

_Last updated: 2026-11-26. Keep this file current; it is how work moves between sessions, accounts and tools (Claude Code, Google Antigravity)._

## 0. How to resume (paste this into a new Claude Code session)

Open Claude Code **in the `swish` folder** (`/Users/parthpanwar/Desktop/swish`), then paste:

> I'm continuing my SWISH project from another account. Read `AGENTS.md` and `docs/HANDOFF.md` fully before doing anything, then skim `docs/02-data-sources.md` §2.3 and `docs/06-mvp-and-roadmap.md`. Start Postgres and check that everything passes (`HANDOFF.md` §3). Then continue from "Next steps" in `HANDOFF.md`, top item first. Work autonomously: don't ask me for approvals or choices unless it's credentials, payments or something destructive. Follow the data rules in `AGENTS.md` strictly: cite everything, never fabricate, never use Spotrac, SalarySwish or Basketball Reference figures. Update `HANDOFF.md` as you finish each piece.

**Same Mac?** Everything (code, Postgres data, raw cache) is already on disk; just start Postgres (§3).

### 0b. Backup plan: Google Antigravity instead of Claude

Antigravity reads project rules from `AGENTS.md` in the workspace folder (official docs: antigravity.google/docs/rules). All SWISH rules live there, so it gets the same instructions as Claude.

1. **Open the folder:** in Antigravity, open `/Users/parthpanwar/Desktop/swish` as the workspace (not a parent folder).
2. **Check the rules loaded:** agent panel menu → Customizations → Rules. `AGENTS.md` should be listed as a workspace rule. If it isn't, create a workspace rule whose text is "Follow every rule in AGENTS.md at the repo root."
3. **Settings:**
   - Use a **planning** mode for anything bigger than a small fix, and review its plan before it acts.
   - Set terminal command execution so it **asks before running** commands. Never set it to auto-run `git push`, database drops or deletions.
   - Pick the most capable model available for data and research work.
4. **Paste the resume prompt** from §0, with one line added at the start:
   > You are taking over from a Claude Code session. Everything you need is in `AGENTS.md` and `docs/HANDOFF.md`, and the code and database are already set up on this Mac.
5. **First task to give it:** run the checks in §3 and report the results before writing code. If they pass, it has a working setup.

**Antigravity-specific cautions:**
- **Browser agent:** never let it open Spotrac, SalarySwish or Basketball Reference, even "just to check". Every contract figure must come from a page cited in the ledger.
- **Research quality:** require it to quote the exact sentence behind each contract figure. Reject figures from AI overviews or search snippets. This is the single most common way bad data gets in.
- **Scripted edits:** have it re-run the full check suite after edits. Formatting can make find-and-replace edits silently miss.
- **Commits:** ask it to commit after each finished piece with a clear message, so you can roll back with `git log` / `git revert` if something goes wrong. Commits made by Antigravity don't need a Claude co-author line.
- **Global rules:** keep project rules in `AGENTS.md`, not in `~/.gemini/GEMINI.md`. That global file is shared with Gemini CLI and would apply to every project.

**Switching back to Claude later:** nothing to convert. `CLAUDE.md` imports `AGENTS.md`, and both tools update the same `docs/HANDOFF.md`.
**Different machine?** See §4 to rebuild. Ingestion is reproducible and takes about an hour.

> ⚠️ **Nothing has been committed to git yet.** Everything is untracked on branch `main`. To make a safety snapshot, run in the `swish` folder:
> `git add -A && git commit -m "SWISH Phases 1-2: ingestion, stats, tracking, CBA, contracts, assumption layer"`
> (`data/raw` and `.env` are gitignored. `data/curated` *is* tracked, as it should be.)

---

## 1. What SWISH is
An AI-powered NBA front-office platform: **Player DNA** (archetypes, similarity, development forecasts), **Trade Lab** (valuation, CBA legality, trade search), **Front Office** (cap management, multi-season Monte Carlo), plus an **AI GM** that answers only through typed tools. Visual style: collage-scrapbook "scouting archive". The full spec is the blueprint in `docs/01-architecture.md` … `docs/08-design-system.md`, approved by the owner.

Roadmap (`docs/06-mvp-and-roadmap.md`): Phase 1 research and architecture ✅ · **Phase 2 data infrastructure (in progress)** · 3 Player DNA · 4 Trade Lab · 5 Front Office · 6 AI GM · 7 polish.

## 2. Current state (verified 2026-11-26)

**Rules file:** `AGENTS.md` (tool-neutral; `CLAUDE.md` imports it).

**Checks:** ruff, ruff format, mypy (strict), `alembic check`, and 137 pytest tests (unit plus DB integration) all pass. Migrations are at **0011**.

### Data in Postgres (`swish` DB)
| What | Coverage | Source |
|---|---|---|
| Players | 5,200 (NBA person ID is the identity anchor), with draft year/round/pick | NBA Stats `commonallplayers`, `drafthistory` |
| Franchises, team eras | 30 franchises; 34 eras from game-log names (e.g. NJN→BKN, Bobcats→Hornets, NOH→NOP) | NBA Stats |
| Games, team/player game logs | **2010-11 → 2026-27** regular season and playoffs: 20,719 games, 438,687 player-games | `leaguegamelog` |
| Player season box and advanced | 12,246 player-seasons (all-teams total row, plus per-team rows derived from logs) | `leaguedashplayerstats` |
| Tracking (8 families), hustle, shot zones | Tracking 2013-14 →, hustle 2015-16 → (2015-16 regular flagged `suspect`), shot zones 2010-11 → | `leaguedashptstats` etc. |
| Metric coverage | Every metric's first/last season with **non-zero** data, 1996-97 → | coverage probe |
| Rosters | All 30 teams, snapshot dated 2026-11-26 (525 players, two-way status) | `commonteamroster` |
| CBA parameters | 2023-24 → 2026-27: cap, tax, aprons, minimum team salary, mid-level exceptions, bi-annual exception (36 values, each cited) | `data/curated/cba/parameters.yaml` |
| Rookie scale | 2024, 2025, 2026 drafts (120% amounts, all rows checked against published totals) | `data/curated/cba/rookie_scale.yaml` |
| Minimum scale | 2023-24 → 2026-27: minimum salary scale by years of service 0-10+ (44 values, each cited) | `data/curated/cba/minimum_scale.yaml` |
| Contracts (ledger) | **BKN 18, MIN 14, DEN 14, BOS 14, NYK 14, LAL 15, GSW 15, PHI 14, DAL 15, MIL 15, MIA 14, PHX 14, OKC 15** (191 contracts, 608 seasons), every claim checked on its cited page | `data/curated/contracts/*.csv` generated by `scripts/curation/*.py` |
| Salary estimates | 582 of 606 contract-seasons (incentive_split 4, max_salary 51, minimum_scale 52, observed_exact 66, observed_rounded 26, reported_total_split 252, rookie_scale 128, two_way_excluded 3) | `finance.salary_estimates` |

### Data-quality results
- Player points equal team points in **41,436 of 41,436** team-games. All IDs resolve. Every blocking check passes in all 33 season partitions.
- Known source quirks are handled and documented in `docs/04-ingestion-strategy.md` §4.8: neutral-site games (11), the cancelled BOS-IND game (2013-04-16), zero-filled pre-coverage seasons, a one-point totals-vs-logs mismatch (2022-23), and the partial 2015-16 hustle sample.

### Payroll today (`swish payroll --team X`)
| Team | 2026-27 estimate | Missing |
|---|---|---|
| BKN | $160.8M (range $144.9M-$166.0M), crosses the cap | none |
| MIN | $227.4M (range $198.6M-$237.5M), above cap, crosses tax/aprons | none |
| DEN | $231.3M (range $217.8M-$242.4M), above cap/tax/1st apron, crosses 2nd apron | none |
| BOS | $201.3M (range $195.9M-$205.0M), above cap, crosses tax level | none |
| NYK | $227.4M (range $212.7M-$242.6M), above cap/tax/1st apron, crosses 2nd apron | none |
| LAL | $174.4M (range $163.0M-$187.2M), crosses the cap, below tax/aprons | none |
| GSW | $216.3M (range $206.0M-$223.7M), above cap/tax, crosses both aprons | none |
| PHI | $216.2M (range $200.7M-$224.9M), above cap/tax, crosses both aprons | none |
| DAL | $170.9M (range $158.4M-$179.3M), crosses the cap, below tax/aprons | none |
| MIL | $151.7M (range $135.1M-$162.8M), below cap | none |
| MIA | $218.5M (range $203.8M-$233.4M), above cap/tax, crosses both aprons | none |
| PHX | $194.2M (range $182.2M-$202.6M), above cap, crosses tax | none |
| OKC | $236.6M (range $203.8M-$241.6M), above cap/tax, crosses both aprons | none |

Excludes dead money, cap holds and incentive bonuses (not modelled).

### Owner decisions (from chat)
- NBA Stats **approved** (personal, non-commercial research; raw caching OK).
- Spotrac **rejected**: it's paid and a licence isn't an option. Contracts come only from the cited curated ledger.
- Work autonomously; don't ask for approvals.

## 3. Daily startup and checks
```bash
cd /Users/parthpanwar/Desktop/swish
/opt/homebrew/opt/postgresql@16/bin/pg_ctl -D /opt/homebrew/var/postgresql@16 -o "-p 5433" -l /tmp/pg.log start
export SWISH_DATABASE_URL="postgresql+psycopg://$(whoami)@localhost:5433/swish"
export SWISH_TEST_DATABASE_URL="postgresql+psycopg://$(whoami)@localhost:5433/swish_test"
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run alembic check && uv run pytest -q
uv run swish payroll --team BKN        # smoke test against real data
```
If `import swish` fails, run `./scripts/setup-dev.sh`. iCloud Desktop sync hides `.pth` files, so the venv must live in `~/.venvs/swish`.

## 4. Rebuilding on a fresh machine
```bash
brew install postgresql@16 uv
./scripts/setup-dev.sh
# start Postgres on port 5433 (see §3), then:
createdb -p 5433 swish && createdb -p 5433 swish_test
uv run alembic upgrade head
uv run swish ingest players
uv run swish ingest probe-coverage --first 1996      # ~500 requests, ~21 min
uv run swish ingest seasons --first 2010             # ~140 requests
uv run swish ingest tracking --first 2010            # ~280 requests (uses probe cache)
uv run swish ingest rosters && uv run swish ingest draft
uv run swish curated load                            # cap params, rookie scale, ledgers, estimates
```
NBA Stats blocks cloud and datacentre IPs, so run ingestion from a home machine. The ingester stops on a block instead of working around it, by design.

## 5. Where things are
| Path | What |
|---|---|
| `src/swish/ingest/` | HTTP framework: rate limiter (2.5 s), retries, circuit breaker, block detection, content-addressed raw store, run recorder, payload cache |
| `src/swish/ingest/sources/nba_stats/` | players, coverage probe, season (games, logs, box, advanced), tracking, rosters, draft |
| `src/swish/ingest/sources/curated/` | CBA params, rookie scale, contract ledger (reader and validators) |
| `src/swish/finance/` | `estimates.py` (assumption-layer rules), `build.py`, `payroll.py` |
| `src/swish/quality/season_checks.py` | reconciliation checks → `raw_meta.data_quality_results` |
| `src/swish/db/models/` | `ref`, `raw_meta`, `stats`, `tracking`, `finance`, `assets` schemas |
| `scripts/curation/` | one script per team ledger (`_common.py` helpers) |
| `docs/sources/*.md` | terms-review record for each source (adapters check `status`) |
| `docs/02-data-sources.md` §2.2-2.3.1 | probed coverage, the contract-data problem, the assumption layer |

CLI: `swish sources | coverage | quality | payroll --team X | curated validate|load | estimates build | ingest players|probe-coverage|replay-coverage|seasons|tracking|rosters|draft`

## 6. Next steps (in priority order)
1. **Rule-based assumption methods implemented (✅ done 2026-11-26):**
   - **Max-salary method:** designated-rookie / Rose Rule (25-30% of cap, 8% raises) and supermax (35% of cap, 8% raises). Covers Edwards and Jokić.
   - **Minimum-salary scale by years of service:** 2023-24 to 2026-27 scales loaded from cited `data/curated/cba/minimum_scale.yaml` and applied based on player experience. Covers Hyland, Lyles, Bagley, Tyus Jones.
   - **Incentive-split method:** bounds base compensation under CBA 15% incentive limit and 8% raise rules. Covers Cam Johnson.
   - All 3 researched teams (BKN, MIN, DEN) now have **0 missing players**.
2. **Research more teams' contracts** with the same method (roster from `assets.roster_snapshots` → search → verify each page with `web-fetch` agents → script in `scripts/curation/` → `swish curated load`). Order: teams that matter for planned Trade Lab demos, then the rest of the league.
3. **Remaining Phase 2 items** (`docs/06-mvp-and-roadmap.md`): play-by-play backfill via SportsDataverse (review `docs/sources/sportsdataverse.md` first, with the owner's approval in chat), lineup stints via the `pbpstats` package, dead money and cap holds, Dagster assets and schedule, data-health page, playoffs coverage probe, play types, defensive matchups, play-in games.
4. Then **Phase 3: Player DNA** (`docs/05-ml-research-plan.md`): feature sets v1 → SWISH-RAPM → GMM archetypes → similarity → projections, each with a model card that beats its baseline on the held-out 2024-25 and 2025-26 seasons.

## 7. Lessons learned (avoid repeating)
- Search summaries mislabel estimates as facts. Verified page reads caught about 10 such errors. Always read the page.
- Scripted string-replace edits failed silently twice after formatting rewrapped lines. Assert matches.
- A split-salary range assuming equal raises collapsed the middle seasons. Bounds now use "tent" profiles (unequal raises allowed).
- `ILIKE '%DEN%'` matched "Golden State". Exact abbreviation now comes first.
- Large single-statement inserts exceed Postgres's 65,535-parameter limit. `db/upsert.py` batches them.
