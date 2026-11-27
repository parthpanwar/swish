# SWISH: handoff

_Last updated: 2026-11-26. Keep this file current; it is how work moves between sessions, accounts and tools (Claude Code, Google Antigravity)._

## 0. How to resume (paste this into a new Claude Code session)

Open Claude Code **in the `swish` folder** (`/Users/parthpanwar/Projects/swish`), then paste:

> I'm continuing my SWISH project from another account. Read `AGENTS.md` and `docs/HANDOFF.md` fully before doing anything, then skim `docs/02-data-sources.md` §2.3 and `docs/06-mvp-and-roadmap.md`. Start Postgres and check that everything passes (`HANDOFF.md` §3). Then continue from "Next steps" in `HANDOFF.md`, top item first. Work autonomously: don't ask me for approvals or choices unless it's credentials, payments or something destructive. Follow the data rules in `AGENTS.md` strictly: cite everything, never fabricate, never use Spotrac, SalarySwish or Basketball Reference figures. Update `HANDOFF.md` as you finish each piece.

**Same Mac?** Everything (code, Postgres data, raw cache) is already on disk; just start Postgres (§3).

### 0b. Backup plan: Google Antigravity instead of Claude

Antigravity reads project rules from `AGENTS.md` in the workspace folder (official docs: antigravity.google/docs/rules). All SWISH rules live there, so it gets the same instructions as Claude.

1. **Open the folder:** in Antigravity, open `/Users/parthpanwar/Projects/swish` as the workspace (not a parent folder).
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

> Work is committed to git on branch `main` (local only, never pushed). Commit after each finished piece.
> (`data/raw` and `.env` are gitignored. `data/curated` *is* tracked, as it should be.)

---

## 1. What SWISH is
An AI-powered NBA front-office platform: **Player DNA** (archetypes, similarity, development forecasts), **Trade Lab** (valuation, CBA legality, trade search), **Front Office** (cap management, multi-season Monte Carlo), plus an **AI GM** that answers only through typed tools. Visual style: "Volt Grid", neo-brutalist (docs/08; replaced the scrapbook look on 2026-11-26). The full spec is the blueprint in `docs/01-architecture.md` … `docs/08-design-system.md`, approved by the owner.

Roadmap (`docs/06-mvp-and-roadmap.md`): Phase 1 research and architecture ✅ · Phase 2 data infrastructure ✅ (all exit criteria met 2026-11-26) · **3 Player DNA (in progress)** · 4 Trade Lab · 5 Front Office · 6 AI GM · 7 polish.

## 2. Current state (verified 2026-11-27)

**Rules file:** `AGENTS.md` (tool-neutral; `CLAUDE.md` imports it).

**Phase status (2026-11-27):**
- **Phases 1-3:** done. The projection rating passes only narrowly.
- **Phase 4 (Trade Lab):** largely done.
  - Built: CBA engine, valuation v2, trade desk, CP-SAT search, discovery, historical backtest, cited pick ledger with derived ownership.
  - Open: a CBA regression suite of real trades (needs historical payrolls) and pick protection terms.
- **Phase 5 (Front Office):** season simulation and lottery, plus the ten-season outlook. Its historical coverage test is blocked: it needs historical contracts.
- **Phase 6 (AI GM on Gemini):** working; the evaluation set is growing to about 50.
- **Phase 7:** accessibility and mobile pass done. Lighthouse and deployment need the owner.

**Checks:** ruff, ruff format, mypy (strict), `alembic check`, and 226 pytest tests (unit plus DB integration) all pass. Migrations are at **0025**. Web (`apps/web`): `tsc`, ESLint and `next build` pass.

### Data in Postgres (`swish` DB)
| What | Coverage | Source |
|---|---|---|
| Players | 5,200 (NBA person ID is the identity anchor), with draft year/round/pick | NBA Stats `commonallplayers`, `drafthistory` |
| Franchises, team eras | 30 franchises; 34 eras from game-log names (e.g. NJN→BKN, Bobcats→Hornets, NOH→NOP) | NBA Stats |
| Games, team/player game logs | **2010-11 → 2026-27** regular season, playoffs and play-in (2020-21 →): 20,764 games (19,389 regular, 1,339 playoffs, 36 play-in), 439,626 player-games | `leaguegamelog` |
| Player season box and advanced | 12,246 player-seasons (all-teams total row, plus per-team rows derived from logs) | `leaguedashplayerstats` |
| Tracking (8 families), hustle, shot zones | Tracking 2013-14 →, hustle 2015-16 → (2015-16 regular flagged `suspect`), shot zones 2010-11 → | `leaguedashptstats` etc. |
| Play types (Synergy) | 2012-13 → 2026-27, offence (11 types) and defence (7), per player-team, regular and playoffs: 104,946 rows. Probed: 2010-11 and 2011-12 empty. Source lists only rows above its possession threshold. | `synergyplaytypes` |
| Defensive matchups | 2016-17 → 2026-27 regular and playoffs: 1,310,742 offence-defence pairs. 2016-17 is a partial sample (flagged `suspect`). Playoffs need `PORound=0`. | `leagueseasonmatchups` |
| Play-by-play and lineup stints | **Complete:** 20,763 of 20,763 played games have events; stints for 20,752 (99.9%); stint points = box score in 41,483 of 41,504 team-games (rest flagged). 2023-24 → now fetched per game; 2010-11 → 2022-23 from SportsDataverse `nba_stats_pbp` files (identical feed, verified on 647 games) | `playbyplayv3` (+ `gamerotation` fallback), ADR 0001; `swish ingest pbp` / `pbp-bulk` |
| Features `player_season_v1` | 8,823 regular-season player-seasons 2010-11 → 2026-27 (5,766 qualified ≥ 500 min; tiers: full 7,423, box 1,400). Rates per 100 poss, shot-diet shares, EB-shrunk TS% (k=136) and rim FG% (k=63), within-season z-scores | `features.player_season_features`, `swish features build` |
| SWISH-RAPM (Phase 3) | model_id 3, **production**: O/D/net per 100 poss with SEs, one window per season 2012-13 → 2025-26 (7,411 ratings). Beats league average, on/off and plain RAPM on both test seasons | `ml.player_ratings`, card `docs/models/rapm.md` |
| Similarity (Phase 3) | model_id 2, **production**: 10 nearest player-seasons with explanations for 4,753 qualified player-seasons (47,530 rows); test recall@10 0.886 | `ml.player_similarity`, card `docs/models/similarity.md` |
| Archetypes (Phase 3) | GMM K=7, model_id 1, **production**; 4,753 qualified full-tier player-seasons 2013-14 → 2026-27 with soft memberships; labels **approved** by the owner 2026-11-26 | `ml.*`, card `docs/models/archetypes.md` |
| Metric coverage | Every metric's first/last season with **non-zero** data, 1996-97 → | coverage probe |
| Rosters | All 30 teams, snapshot dated 2026-11-26 (525 players, two-way status) | `commonteamroster` |
| CBA parameters | 2023-24 → 2026-27: cap, tax, aprons, minimum team salary, mid-level exceptions, bi-annual exception (36 values, each cited) | `data/curated/cba/parameters.yaml` |
| Rookie scale | 2024, 2025, 2026 drafts (120% amounts, all rows checked against published totals) | `data/curated/cba/rookie_scale.yaml` |
| Minimum scale | 2023-24 → 2026-27: minimum salary scale by years of service 0-10+ (44 values, each cited) | `data/curated/cba/minimum_scale.yaml` |
| Contracts (ledger) | **All 30 teams curated** (438 contracts, 1,448 seasons), every claim checked on its cited page | `data/curated/contracts/*.csv` generated by `scripts/curation/*.py` |
| Salary estimates | 1,422 of 1,446 contract-seasons (incentive_split 4, max_salary 96, minimum_scale 164, observed_exact 90, observed_rounded 27, reported_total_split 642, rookie_scale 396, two_way_excluded 3) | `finance.salary_estimates` |

### Data-quality results
- Player points equal team points in **41,436 of 41,436** team-games. All IDs resolve. Every blocking check passes in all 33 season partitions.
- Known source quirks are handled and documented in `docs/04-ingestion-strategy.md` §4.8: neutral-site games (11), the cancelled BOS-IND game (2013-04-16), zero-filled pre-coverage seasons, a one-point totals-vs-logs mismatch (2022-23), a zero-minute game-log row (2021-22 playoffs), the partial 2015-16 hustle sample and the partial 2016-17 matchups.
- **`swish health`** writes `reports/data-health.html` (gitignored) with coverage per season, failed checks (explained or not), latest runs and the Phase 2 exit criteria. On 2026-11-26: points reconcile 100%, 0 unresolved IDs, all flags explained; the play-by-play criteria wait on the backfill.
- **Identity review queue:** 0 pending. Reviewed aliases live in `data/curated/identity/player_aliases.yaml` (evidence cites raw payloads by sha256; loaded by `swish curated load`, `match_method = 'reviewed_alias'`). First alias: Synergy ID `267634` → Milos Teodosic (NBA person 1628462), approved by the owner in chat 2026-11-26; his 16 play-type rows (2017-18, 2018-19) are loaded.
- Unexplained (documented, not a failed check): play-type playoff rows drop from ~2,300-2,900 to ~810-860 per postseason from 2023-24.

### Payroll across all 30 NBA teams (`swish payroll --team X`)
All 30 teams have **0 missing players** on their 2026-27 roster snapshot:

| Team | 2026-27 estimate | Range | Missing |
|---|---|---|---|
| ATL | $193.97M | $178.03M-$205.93M | 0 |
| BKN | $160.80M | $144.92M-$165.98M | 0 |
| BOS | $201.31M | $195.94M-$204.97M | 0 |
| CHA | $144.42M | $119.80M-$152.93M | 0 |
| CHI | $166.05M | $148.26M-$174.14M | 0 |
| CLE | $211.96M | $193.73M-$221.61M | 0 |
| DAL | $170.89M | $154.91M-$179.44M | 0 |
| DEN | $231.25M | $217.82M-$242.35M | 0 |
| DET | $188.56M | $165.67M-$200.95M | 0 |
| GSW | $216.25M | $206.00M-$223.70M | 0 |
| HOU | $207.62M | $191.46M-$222.70M | 0 |
| IND | $206.41M | $188.94M-$214.84M | 0 |
| LAC | $184.62M | $168.15M-$188.13M | 0 |
| LAL | $174.40M | $163.01M-$187.18M | 0 |
| MEM | $113.20M | $92.62M-$118.93M | 0 |
| MIA | $218.46M | $203.77M-$233.37M | 0 |
| MIL | $151.70M | $135.07M-$162.78M | 0 |
| MIN | $227.43M | $198.55M-$237.50M | 0 |
| NOP | $199.02M | $171.98M-$209.39M | 0 |
| NYK | $227.44M | $212.67M-$242.64M | 0 |
| OKC | $236.60M | $203.76M-$241.56M | 0 |
| ORL | $237.76M | $203.06M-$242.10M | 0 |
| PHI | $216.23M | $206.61M-$216.51M | 0 |
| PHX | $194.20M | $182.17M-$202.57M | 0 |
| POR | $234.45M | $208.02M-$243.79M | 0 |
| SAC | $194.87M | $169.80M-$214.10M | 0 |
| SAS | $187.68M | $157.28M-$201.71M | 0 |
| TOR | $212.32M | $186.46M-$231.26M | 0 |
| UTA | $185.95M | $157.64M-$200.91M | 0 |
| WAS | $230.39M | $189.59M-$247.68M | 0 |

Excludes incentive bonuses (not modelled). Dead money and cap holds are wired into `swish payroll` (tables `finance.dead_money`, `finance.cap_holds`), but no entries are curated yet (`data/curated/cba/dead_money.yaml` is empty), so these totals are unchanged.

### Web app (updated 2026-11-27)
A read-only **FastAPI** (`src/swish/api/`) and a **Next.js 16** app (`apps/web/`, "Volt Grid" styling from `docs/08`).

**Pages:**
- `/`: home page: one-screen hero (player search, live cap facts ribbon) and four doors (Payroll board, Player DNA, Trade Lab, AI GM).
- `/teams`: payroll board for all 30 teams against cap, tax and aprons (the nav's "Payroll").
- `/teams/[abbr]`: payroll ledger, with each salary observed, assumed with a range, or missing, and its cited source. Also the draft-picks grid and the ten-season outlook.
- `/players` and `/players/[id]`: stats, play types, matchups, archetypes, comparables, RAPM, undervaluation.
- `/compare`: comparison board.
- `/archetypes`: archetype map.
- `/season`: simulated 2026-27 standings, playoff and title odds, 2027 lottery odds.
- `/trade`: trade desk with CBA legality, value change and pick-ownership checks.
- `/gm`: AI GM, grounded answers with an evidence trail.

**API:**
- `/teams`, `/teams/{abbr}/payroll`, `/teams/{abbr}/picks`
- `/players/search`, `/players/{id}`
- `/archetypes/map`
- `/sim/season`, `/sim/franchise`
- `POST /trades/evaluate`, `/trades/search`
- `POST /gm/ask`

Every number is labelled observed, assumed, predicted or simulated.

### Owner decisions (from chat)
- NBA Stats **approved** (personal, non-commercial research; raw caching OK).
- Spotrac **rejected**: it's paid and a licence isn't an option. Contracts come only from the cited curated ledger.
- Work autonomously; don't ask for approvals.
- 2026-11-26: approved mapping Synergy ID 267634 to Milos Teodosic; asked for the first web slice before Phase 3.
- 2026-11-26: Phase 4 sources: NBA.com player movement for transactions, cited manual curation for picks and protections (Basketball Reference stays rejected under its own data-use terms).
- 2026-11-26: approved SportsDataverse as a source (`docs/sources/sportsdataverse.md`). Its `nba_stats_pbp` release has bulk NBA Stats play-by-play per season.
- 2026-11-26: approved the 7 archetype labels (Primary Creator, Pass-First Guard, Off-Ball Scoring Wing, Spot-Up Corner Shooter, Low-Usage Defensive Forward, Two-Way Scoring Big, Rim-Running Center).
- 2026-11-26: rejected the scrapbook UI; new direction "Volt Grid" (neo-brutalist, volt accent) from a supplied reference image, colours not copied.

## 3. Daily startup and checks
**Project location (2026-11-27):** moved from `~/Desktop/swish` to `~/Projects/swish`.
- **Why:** macOS blocks background jobs from reading the Desktop, and iCloud Desktop sync was creating duplicate files in `.next`.
- **After the move:** reran `uv sync --reinstall` so the tool launchers point at the new path. All checks and the web build pass.

**Daily refresh (installed 2026-11-27):**
- **What runs:** `scripts/daily_refresh.sh`, the same steps as the Dagster jobs: players, rosters, curated load, the current season's stats, tracking, play types, matchups, play-by-play, transactions, schedule, standings, contract surplus, season simulation.
- **When:** a launchd agent (`com.swish.daily-refresh`, installed by `scripts/install_daily_refresh.sh`) runs it at 13:00 local time. If the Mac was asleep, it runs once on wake.
- **Safeguards:** starts Postgres if it's down; a lock prevents overlapping runs; a failed step is logged and the rest still run.
- **Logs:** `~/Library/Logs/swish/daily-YYYY-MM-DD.log`.
- **Commands:** run now with `launchctl kickstart gui/$(id -u)/com.swish.daily-refresh`; remove with `./scripts/install_daily_refresh.sh --remove`.
- **Not refreshed daily:** model refits (RAPM, archetypes, similarity, undervaluation). Rerun those with `swish ml ...` when wanted.

```bash
cd /Users/parthpanwar/Projects/swish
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

| `src/swish/ingest/sources/nba_stats/pbp.py`, `pbp_load.py` | play-by-play parser and SWISH's own stint builder (ADR 0001) |
| `src/swish/ingest/sources/nba_stats/playtypes.py` | play types and defensive matchups |
| `src/swish/orchestration/definitions.py` | Dagster assets (season partitions), daily schedules. `uv run dagster dev -m swish.orchestration.definitions` |
| `src/swish/quality/health.py` | data-health page and Phase 2 exit criteria |
| `docs/adr/` | decision records (0001: play-by-play from NBA Stats) |

CLI: `swish sources | coverage | quality | health | payroll --team X | curated validate|load | estimates build | ingest players|probe-coverage|replay-coverage|seasons|tracking|rosters|draft|playtypes|matchups|pbp`

## 6. Next steps (in priority order)
0. **Payroll audit, 2026-11-28 (✅ done; see `docs/audits/payroll-2026-27-corrections.md`).** Dead money was never populated, so it now has 22 cited 2026-27 charges ($120.4M). 90 cited per-season salaries come in through `scripts/curation/season_salaries.py` (applied by `_common.write`). Six stale contracts are fixed: Young, Reaves and Green declined options; Dončić; Ayton and Middleton ran a season too long. Porter Jr. is added. Rookie-max point estimates now use 25%. The payroll query skips declined option seasons. Observed lines rose from 19% to 35%, and 0 are missing. Regenerate the report with `uv run python scripts/audit_payrolls.py`. **Next:** cite exact salaries for the remaining 114 even-split contracts (largest first); Hoops Rumors refused connections after about 200 reads, so pace the reads. Spotrac stays rejected (HTTP 402 to automated access, terms unreadable; `docs/sources/spotrac.md`).
1. **Rule-based assumption methods implemented (✅ done 2026-11-26):**
   - **Max-salary method:** designated-rookie / Rose Rule (25-30% of cap, 8% raises) and supermax (35% of cap, 8% raises). Covers Edwards and Jokić.
   - **Minimum-salary scale by years of service:** 2023-24 to 2026-27 scales loaded from cited `data/curated/cba/minimum_scale.yaml` and applied based on player experience.
   - **Incentive-split method:** bounds base compensation under CBA 15% incentive limit and 8% raise rules.
   - **All 30 teams curated and loaded (✅ done 2026-11-26):** All 30 NBA teams now have 100% contract ledger coverage for 2026-27 with **0 missing players**.
   - **Dead money and cap holds modelled (✅ done 2026-11-26):** Tables `finance.dead_money` and `finance.cap_holds` added in migration `0012`, with curated loader in `data/curated/cba/dead_money.yaml` and integrated into `swish payroll`.
2. **Phase 2 built (✅ 2026-11-26):** play-in games, play types, defensive matchups, play-by-play + lineup stints (NBA Stats, ADR 0001, not SportsDataverse, which is still `pending_review` and ESPN-derived), Dagster assets and schedules, data-health page.
3. **Phase 2 wrap-up:**
   - ✅ Play-by-play complete (see the data table); `swish health` shows all five exit criteria met (0 unexplained flags).
   - ✅ Playoffs coverage probe (992 requests, run 793, finished 2026-11-26 20:27).
   - Daily refresh: `swish ingest pbp` (current season, per game) and the Dagster `season_refresh` job. Rebuild after a stint-builder change: `swish ingest pbp-bulk --first 2010 --last 2022 --rebuild` (local files) and `swish ingest pbp --first 2010 --rebuild` (NBA-fetched games, from cache).
4. **Phase 3: Player DNA (in progress)** (`docs/05-ml-research-plan.md`):
   - ✅ Feature set v1 (`src/swish/features/player_season.py`).
   - ✅ Archetypes, production (`docs/models/archetypes.md`). To change a label: edit `src/swish/models/archetypes/labels_gmm_full_k7_v1.yaml`, then `swish ml label-archetypes --model-id 1`.
   - ✅ Similarity, production (`docs/models/similarity.md`); `swish ml similarity`.
   - ✅ SWISH-RAPM, production (`docs/models/rapm.md`); evaluate with `research/experiments/rapm_eval.py`, store with `swish ml rapm --last 2025`.
   - ✅ Player page shows archetype mix, comparables and RAPM (orange = predicted, with ±1 SE).
   - 🟡 Projections v1 (`docs/models/projections.md`, `research/experiments/projection_eval.py`): Marcel vs quantile GBM vs a validation-weighted stack, h = 1 and 3. **Minutes and P(in league) beat their baselines on both test seasons; the single-season RAPM projection ties Marcel** (wins one test season, loses the other at each horizon), so the MVP criterion isn't met for the rating yet. v2 experiments (2026-11-26, validation only): possession weights, a Marcel feature, residual boosting and comparables all fail to beat v1, so v1 stays and the test seasons were not reopened (card, "v2 experiments"). **Multi-season target (t+1..t+3, possession-weighted RAPM):** the stack narrowly beats Marcel on test CRPS in both windows (0.788 vs 0.789; 0.784 vs 0.794). MAE is mixed, and the target was chosen after the test seasons had been seen (disclosed on the card).
   - ✅ Undervaluation score, production (model_id 5, `docs/models/undervaluation.md`): test incremental R² +0.107 at t+3.
   - ✅ Comparison board (`/compare`) and archetype map (`/archetypes`) UIs.
   - Phase 3 exit: every model meets its criterion. The rating projection passes only narrowly, with the multi-season target.
   - v2 ideas: assisted-shot rates and garbage-time filtering from play-by-play, matchup-based perimeter defence, a box-only archetype tier for 2010-12, SportsDataverse `nba_stats_game_lineups` in place of `gamerotation` requests.
5. **Phase 4 (Trade Lab), in progress:**
   - ✅ Transactions from NBA.com player movement (8,843 transactions, July 2015 on). Picks show only as "draft consideration".
   - ✅ Trade salary-matching engine `swish.finance.trade_rules`, rules cited in `data/curated/cba/trade_rules.yaml` (CBA 6(j), 2(e); source is a public transcription of the 2023 CBA). Not modelled yet: the cash limit (8(a); its sentence isn't read verbatim yet), aggregation timing, unprotected salary, Second Apron pick freeze. The Apron Team Salary is approximated by Team Salary.
   - ✅ 8(a) cash limit (5.15% of cap, paid + received, not netted) added to `trade_rules`.
   - 🟡 **Pick ledger:** `assets.pick_movements` (migrations 0019, 0023), loaded from `data/curated/picks/pick_movements.yaml`.
     - **Contents:** 299 movements (83 first-round picks, 14 with stated protection terms), observed wording only.
       - **Trackers:** eleven NBA.com trackers, the 2021 offseason through the 2026 Draft & offseason. That covers every trade NBA.com lists that moved a 2027+ pick since July 2021.
       - **2026-27 so far:** one in-season trade (Nov. 8, 2026, from the NBA feed plus the Thunder release). NBA.com has no 2026-27 tracker yet: check new trades in `assets.transactions` and add them from team releases.
       - **Protection sources:** `protection_source_url` (migration 0025) cites terms taken from another page. The Gobert 2029 first is "Top 5 protection" (NBA.com takeaways piece). Atlanta's 2027 second to Dallas is "top-55 protected" (Mavericks release). Releases checked without more detail: the Thunder's 2026-07-19 release and the Pistons' six-team release. DEN 2027 and SAC 2027 firsts to OKC were checked: their official releases say only "protected".
     - **Unknowns:** date, round and count stay NULL where the page omits them.
     - ✅ **Ownership derived** (`src/swish/trade/picks.py`; `swish picks report [--team X]`; `GET /teams/{abbr}/picks`; team-page "Draft picks" grid; AI GM tool `team_picks`):
       - **Method:** computed on request, so it never goes stale. A pick's identity is (year, round, original team), and it's followed through every movement.
       - **Results (2027-33, 420 picks):** 120 traded with consistent chains, 284 with no recorded trade since July 2021, 16 inconsistent.
       - **Inconsistent chains:** all second-rounders. The source leaves the original team ambiguous, e.g. two different "2027 second-round pick (via Atlanta)" lines. They're flagged, not guessed; `swish picks report` lists them for curation.
       - **Listed separately, not as owned:** 35 swap rights, 15 conditional picks (shown as owed and received, e.g. Utah's "least favorable" firsts to Phoenix) and 76 unspecified picks.
       - **Assumed own:** a movement with no named original team is treated as the sender's own pick, labelled `assumed_own`.
     - **Still needed:**
       - protection terms from team releases (many trackers say only "protected" or "conditional");
       - resolving the 16 inconsistent chains from team releases;
       - 2020-21 and earlier trades, rare for 2027+ picks;
       - (done) pick ownership in the trade desk, see below.
   - ✅ **Trade desk pick checks** (`trade/evaluate.py pick_checks`, `pick_checks` in `POST /trades/evaluate`, "Pick ownership" panel on `/trade`):
     - **Statuses:** each pick a team sends is `ok`, `not_held` (with the ledger's holder), `uncertain` (inconsistent chain or outside 2027-33) or `encumbered` (a conditional pick the team owes names it).
     - **Flags, doesn't block:** the ledger can't see trades before July 2021.
     - **Offered picks:** the trade page now offers the picks each team holds per the ledger, not just its own.
   - ✅ **Trade season impact (Phase 5 scenario comparison)** (`trade/evaluate.season_impact`, `POST /trades/impact`, "Also simulate this season's impact" on `/trade`, GM tool `trade_season_impact`):
     - **Method:** rerun the season simulation with the players moved (3,000 runs each way, same random draws). Each team's strength shifts by the change in its calibrated roster rating; games already played keep their results.
     - **Example:** Boston sending Derrick White for Coby White: Boston 56.4 → 53.2 wins and 26.8% → 13.9% title odds; Charlotte 27.9 → 31.2 wins.
   - ✅ **Phase 5 exceptions engine** (`finance/exceptions.py`, rules cited in `data/curated/cba/exception_rules.yaml`, `GET /teams/{abbr}/exceptions`, team-page "Signing exceptions", GM tool `team_exceptions`):
     - **Rules applied:** Non-Taxpayer MLE hard-caps at the first apron (row B) and is blocked far under the cap (6(n)(1)). Taxpayer MLE only above the first apron after use, hard cap at the second (6(f), row K). Room MLE below the cap (6(g)). Bi-annual hard-caps at the first apron (row A), with 6(n)(1).
     - **Statuses:** available, partial, unavailable, or uncertain when the payroll range straddles a threshold.
     - **Not tracked:** prior use of exceptions.
   - ✅ **Discovery** (`trade/discovery.py`, `GET /teams/{abbr}/targets`, GM tool `trade_targets`):
     - **Method:** a team's minutes-weighted archetype mix against the average of the eight strongest simulated teams. The largest gaps then point to players on other teams (archetype membership ≥ 0.5) with positive contract surplus.
     - **Example:** Washington has 0% "Spot-Up Corner Shooter" minutes against 15.5% for contenders.
     - **Use:** leads for the trade desk, not recommendations.
   - ✅ **Rules engine fix:** a team taking back no salary (picks-only trades) is legal, covered by "no_incoming_salary". It had been reported illegal or uncertain. Ownership will be derived once coverage is complete.
   - **Sources:** hoopsrumors.com refuses TCP connections from this network (checked 2026-11-26 after the owner approved it in the browser pane). That's the site's block, not bypassed. RealGM is **rejected**: its terms ban automated access and any non-entertainment use (`docs/sources/realgm.md`).
   - ✅ Valuation basis v1 (`docs/models/valuation.md`, experimental): replacement level −0.58 net, points above replacement, draft value-by-slot curve with band quantiles.
   - ✅ Market value curve plus contract surplus (`swish ml surplus`, `ml.contract_surplus`, model_id 6, candidate; migration 0020): CV MAE 0.044 vs flat 0.055; PAR held constant, no aging yet.
   - Who Gets the Pick? reviewed: leads only, not a data source (`docs/sources/whogetsthepick.md`).
   - ✅ Schedule and conference data:
     - `swish ingest schedule`: 930 unplayed 2026-27 games. NBA Cup knockout games aren't scheduled yet.
     - `swish ingest standings`: `ref.team_seasons`, migration 0021.
   - ✅ Team strength (`src/swish/models/team_strength/model.py`): minutes-weighted RAPM, calibrated to margin of victory. Backtest 2015-16 to 2025-26: RMSE 3.66 vs 4.05 for a regressed-last-season baseline; better in 10 of 11 seasons. Season-start rosters are known, a mild leak.
   - ✅ Season Monte Carlo plus the 2027 "3-2-1" lottery:
     - **Code and storage:** `season.py`, `swish sim season`, `sim.*` tables (migration 0022). 10k iterations take about 15 s.
     - **Lottery rules:** `data/curated/draft/lottery_2027.yaml`, cited to pr.nba.com. WAS can't get No. 1 and UTA can't get a top-5 pick.
     - **Validated:** the official odds PDF (supplied by the owner) was read. The simulator matches its odds table to rounding; see `lottery_2027.yaml` and `docs/models/season_sim.md`.
     - **Backtest from opening night:** 80% win bands covered 81.8% of team-seasons. Playoff Brier 0.159 vs 0.213 baseline.
   - ✅ Trade desk:
     - **API:** `POST /trades/evaluate` returns legality at the estimate and at both ends of the salary ranges, kept separate from value (2026-27 surplus, PAR, pick PAR).
     - **Pages:** `/trade` and `/season`.
   - ✅ CP-SAT trade search (`GET /trades/search`, OR-Tools): every package is re-checked by the rules engine. With one shared value scale, surplus is zero-sum, so at tolerance 0 it finds "fair" packages. Win-win needs team-specific weights (contender vs rebuilder): next.
   - ✅ Historical trade backtest (`docs/models/trade_backtest.md`), players only, 183 trades:
     - **Ranking:** Spearman 0.31 vs 0.02 for the PPG baseline.
     - **Picking winners:** ties the "best scorer" heuristic (59.4%).
     - **Calibration:** over-confident by about 2x.
   - ✅ **Phase 5:** multi-season franchise sim v1 (`src/swish/models/franchise/multiseason.py`, `GET /sim/franchise`, team-page "Ten-season outlook").
     - **Method:** empirical age curve, contract expiry with labelled re-sign policy (default 0.6), league re-centred each season.
     - **Speed:** 10 seasons × 10k iterations in about 1 s; the target is < 60 s, tested.
     - **Validation blocked:** the coverage test on historical starting points needs historical contracts, which the ledger doesn't have.
   - ✅ **AI GM readability (2026-11-27):**
     - **Tool results:** formatted for the model ($48.97M, 34.8%, plain keys such as `playoff_odds`; `gm/tools.py humanize`).
     - **Page:** `/gm` renders the answer as Markdown, with HTML escaped and section headings.
     - **Instructions:** the GM names players and teams in words, never ids or field names.
     - **Grounding fix:** negative money ("-$6.15M") is now matched.
   - ✅ **Phase 7 start, accessibility and mobile (2026-11-27):**
     - **Audit:** 8 pages checked; no unlabelled controls, images without alt text, or duplicate h1.
     - **Contrast:** red chip 2.8:1, fixed with a theme-aware `--on-red`. Light-theme orange text 3.1:1, fixed with `--orange-ink`. Both themes now clean.
     - **Keyboard:** skip link added, plus focus rings on select, textarea and summary.
     - **Phones:** no horizontal scroll at 375px (the header wraps and the nav scrolls).
     - **API latency:** under 50 ms for most endpoints; trade search 0.5 s; franchise sim 0.9 s.
     - **Not done:** Lighthouse scores (no Lighthouse run here), deployment (needs the owner).
   - 🟡 **Phase 6, AI GM (owner chose Gemini via Google AI Studio, 2026-11-27).**
     - **Code:**
       - `src/swish/gm/`: `tools.py` (10 tools over SWISH data), `grounding.py` (every number and player name must appear in that turn's tool results), `agent.py` (loop, one repair round, then strip ungrounded sentences; `GeminiClient` adapter).
       - Surfaces: `POST /gm/ask`, `swish gm ask "..."`, `/gm` page with the evidence trail.
       - Unit tests use a scripted model.
     - **Key:** the owner sets `SWISH_GEMINI_API_KEY` (or `GEMINI_API_KEY`) in their shell or the git-ignored `.env`. The model is `SWISH_GEMINI_MODEL`, default `gemini-3.8-flash`, with lite fallbacks. Without a key, the endpoint returns 503.
     - ✅ **Evaluated** (`docs/models/ai_gm.md`): 20/20 correct, 0% grounding failures in final answers, 30% needed one repair round.
     - **Model availability:** `gemini-2.5-*` is closed to new accounts. `gemini-3.8-flash` was overloaded (503) throughout, so the lite fallbacks answered.
     - **48-question run:** 95.8% correct, 2.1% grounding failures (target < 1% not met).
     - **98-question run after fixes:** 82/82 answered questions correct; 16 unanswered because Gemini was fully overloaded; 1 grounding flag (season-label format, since fixed in the checker). Next: rerun when Gemini is less loaded to confirm < 1% on a full run.
   - ✅ **Valuation v2** (`docs/models/valuation.md`):
     - **Expected PAR:** age-aware, beats raw PAR on validation and test.
     - **Surplus v2:** model_id 7.
     - **Trade backtest:** now 63.5% on clear trades, beating the best-scorer heuristic (59.4%); calibration slope 0.63.
     - **Team timelines:** alpha from P(playoffs) gives win-win trade search, with the second-apron aggregation ban encoded.
   - Next:
     - real-trades CBA regression suite (needs historical payrolls). First real case found: the Nov. 2026 Clifford trade used a stored trade exception (TPE). TPEs are now an input: `check_team(stored_tpe=...)`, `stored_tpe` in `POST /trades/evaluate`, "Stored trade exception" on `/trade`, tested. TPE amounts aren't curated, and row F's timing rule isn't modelled.
     - more pick protection terms from team releases (most say only "protected")
     - resolving the 18 inconsistent pick chains (`swish picks report`). Checked without resolution: Celtics Vučević release ("a future second-round pick"), Mavericks/Thunder/Pistons July 2026 releases. Team releases rarely identify second-round picks precisely.
     - grow the AI GM evaluation toward 100 questions
6. **Phase 4 (Trade Lab) sources, decided by the owner 2026-11-26:** transactions from NBA.com's player-movement feed (under the approved NBA terms), and the draft-pick ownership/protections ledger curated by hand with a cited source per row, like contracts. In practice: NBA.com trade trackers and team releases (Hoops Rumors refuses connections from this network; RealGM and Who Gets the Pick? are not usable, see `docs/sources/`). Basketball Reference stays rejected: its data-use policy (read 2026-11-26) forbids building tools or databases from its data and any AI/ML use, and it blocks automated clients.

## 7. Lessons learned (avoid repeating)
- `swish curated load` reloads contracts with new ids, which deletes `ml.contract_surplus` rows (FK cascade, migration 0024). Rerun `uv run swish ml surplus` after every contract reload. The Dagster `daily_models` job (11:00 ET) does this automatically: `contract_surplus` depends on `curated`. The same job refreshes the schedule and standings and reruns the 10k season simulation.
- Never pipe `pytest` into `tail` inside an `&&` chain: the pipe hides the exit code, and a commit went through with failing tests (fixed in the next commit).
- Search summaries mislabel estimates as facts. Verified page reads caught about 10 such errors. Always read the page.
- Scripted string-replace edits failed silently twice after formatting rewrapped lines. Assert matches.
- A split-salary range assuming equal raises collapsed the middle seasons. Bounds now use "tent" profiles (unequal raises allowed).
- `ILIKE '%DEN%'` matched "Golden State". Exact abbreviation now comes first.
- Large single-statement inserts exceed Postgres's 65,535-parameter limit. `db/upsert.py` batches them.
- Probe coverage starts instead of trusting the blueprint: play types start in 2012-13, not ~2015-16. Empty responses can also be a missing parameter (matchup playoffs needed `PORound=0`), so check the echoed `parameters` before calling a season "not covered".
- `playbyplayv3` substitutions name the incoming player only in text, with suffixes dropped ("Butler" = Jimmy Butler III) and multi-letter abbreviations for shared surnames ("Shel. Williams").
- More `playbyplayv3` quirks (2026-11-26), all handled in `pbp.py` and tested: umlaut spellings ("Pöltl" vs "Poeltl"), only the last word of a multi-word surname ("Niederhauser"), NBA's own index storing Cui Yongxi as "Cui Cui" (resolved via `gamerotation`), blank substitution text (every sub in 0022600265), bench technicals at the start of a period, stale scores on period markers, and **older feeds writing 0-0 on non-scoring rows**. That last one silently put all of a period's points in the wrong stints while game totals still matched; per-stint checks (no negative points, stint points = box score for every team-game) now catch it. Lesson: check the split, not just the total.
- A background job started with `&` ignores SIGINT; stop it with SIGTERM and mark its `raw_meta.ingestion_runs` row by hand.
