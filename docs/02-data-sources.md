# 2. Data-Source Availability and Licensing Assessment

> **Not legal advice.** This is an engineering assessment as of 2026-11-25. Each source below that is marked *Verify* needs a human to read its current Terms of Use before any automated access. Phase 1 includes that review (see §2.4).

## 2.1 Summary decisions

| # | Source | Intended use | Access method | Terms posture (what we know) | Decision |
|---|---|---|---|---|---|
| 1 | **NBA Stats** (stats.nba.com) via **nba_api** | Player and team season stats, advanced, shooting, tracking, hustle, defence, game logs, lineups, play-by-play, shot charts | Undocumented JSON endpoints wrapped by `nba_api` | NBA.com terms allow personal, non-commercial use. Endpoints are undocumented and change often. Community reports say cloud/datacentre IPs get blocked and headers alone don't fix it. | **Primary stats source.** Use it at low request rates from a residential/dev machine, cache everything, and never depend on live calls in CI. Re-review if SWISH becomes commercial. |
| 2 | **SportsDataverse / hoopR data releases** | Bulk ESPN-derived play-by-play and box scores, 2002→present | Versioned Parquet/CSV GitHub release assets (`sportsdataverse-data`) | The library code is openly licensed. The underlying data comes from ESPN, so redistribution follows ESPN's terms. | **Use** as the reproducible bulk backfill and as a cross-check against NBA Stats. CI fixtures come from here. |
| 3 | **pbpstats** (Python package) | Turning NBA play-by-play into possessions, lineups, on/off stints | We run it locally on NBA Stats play-by-play we already fetched | Open-source package. Parsing locally avoids hitting pbpstats.com at all. | **Use the package.** The hosted pbpstats.com API is *Verify* and is not needed for the MVP. |
| 4 | **Basketball Reference** (Sports Reference) | Pre-1996 history, transactions, contracts | HTML | Sports Reference's data-use page says scraped data should not be used to build websites or tools, or to train generative AI models, without permission. It rate-limits bots, with blocks that reset after 24 hours. It offers paid licences. | **Do not ingest automatically.** SWISH is a tool, so this falls under their restriction. Use it only for manual spot-checks by a human, or buy a licence. Get pre-1996 history from NBA Stats `playercareerstats` instead. |
| 5 | **ESPN** | Rosters, game logs, play-by-play | Undocumented JSON (site.api.espn.com) | No public licence, and the terms restrict automated use. | **Indirect only**, through SportsDataverse releases (row 2). No direct scraping. |
| 6 | **Spotrac** | Contracts, cap holds, guarantees, options | HTML | Paid product. Reviewed by the project owner on 2026-11-26; a licence is not an option. | **Rejected.** Contracts come from the curated ledger (§2.3, option 2). |
| 7 | **RealGM** | Transactions, draft history, future pick obligations | HTML | Not reviewed. | **Verify.** Until then, use only for manual citation. |
| 8 | **NBA.com Transactions** | Official trades, signings, waivers | The page loads a JSON player-movement feed (to be confirmed in Phase 1) | Covered by NBA.com terms (same as row 1). | **Use** if the feed is confirmed. Otherwise use curated entry with citations. |
| 9 | **Fanspo** | Pick ownership, trade machine reference | Web app | No public API that we know of. | **Reference only.** We check our curated pick ledger against it by hand. |
| 10 | **Dunks & Threes (EPM)** | Impact metric | Subscription web | Paid product. | **Do not ingest.** If the user holds a licence, add an optional `user_licensed` adapter that is off by default. We build our own impact metric instead (see ML plan §5.3). |
| 11 | **Cleaning the Glass** | Four factors, garbage-time-filtered stats | Subscription web | Paid product with no redistribution. | **Do not ingest.** We can rebuild garbage-time filtering ourselves from play-by-play using a published method. |
| 12 | **BBall Index** | Skill grades, role labels | Subscription | Paid product. | **Do not ingest.** We may use its published *methodology articles* as research references, with citation. |
| 13 | **Thinking Basketball** | Archetype and evaluation theory | Articles and video | It isn't a dataset. | **Research reference only**, cited in docs. |
| 14 | **Official CBA text and league salary memos** | Cap, tax, aprons, exceptions, matching rules | PDF and press releases | Public. | **Use.** Parameters are entered by hand into `cba/params/*.yaml`, with a citation for each value. |

### Verified season parameters (for `cba/params`)

| Season | Cap | Tax | 1st apron | 2nd apron | Min team salary | Source |
|---|---|---|---|---|---|---|
| 2025-26 | $154.647M | $187.895M | $195.945M | $207.824M | $139.182M | NBA PR, June 2025 |
| 2026-27 | $164.961M | $200.428M | $209.015M | $221.686M | $148.465M | NBA PR, 2026 |

Older seasons will be filled in from league releases in Phase 2. Each row gets a source URL.

## 2.2 Expected historical coverage (to be confirmed by the coverage probe)

The Phase 1 coverage probe asks each endpoint for each season and writes what actually comes back to `ref.metric_coverage`. Nothing downstream assumes a metric exists before its probed `first_season`. Run `uv run swish coverage` for the live table.

### Probed (2026-11-25, regular season, seasons 1996-97 → 2026-27, 496 requests, 0 failures)

| Family (`nba_stats.<family>.*`) | First season with data | Notes |
|---|---|---|
| `player_base` (traditional box) | 1996-97 | 441 players in 1996-97 → 582 in 2025-26. 2026-27 is partial (481, season in progress). |
| `player_advanced`, `player_misc`, `player_scoring`, `player_usage`, `player_defense` | 1996-97 | `player_defense` is the box-score *Defense* measure type (DEF_RATING, STL, BLK …), not tracking. |
| `shot_locations` (by zone) | 1996-97 | |
| All 8 tracking families (drives, passing, possessions, catch-and-shoot, pull-up, rebounding, defense, speed/distance) | **2013-14** | Before 2013-14 the endpoint returns **0, not null**, for tracking counts. Coverage counts only non-zero values (`n_nonzero`, migration 0002). |
| `hustle`: deflections, contests, charges, screen assists | **2016-17** regular season (2015-16 playoffs) | The 2015-16 *regular season* is a pilot sample: at most 2 games per player, about 1% of games played. It is stored with `quality_flag = 'suspect'` and must not be used as a season. |
| `hustle`: box-outs, loose balls recovered | **2017-18** | Two years later than the rest of the family. |

### Not yet probed (expected)

| Metric family | Expected first season | Source |
|---|---|---|
| Traditional box (career) | Back to the league's early years for career totals. Per-game detail is thinner before the 1970s. | NBA Stats |
| Play-by-play | 1996-97 (NBA Stats), 2002 (SportsDataverse) | Both |
| Play types | 2012-13 (probed 2026-11-26; 2010-11 and 2011-12 empty). Rows only above the source's possession threshold (10 in 2025-26). Playoff rows drop from ~2,300-2,900 to ~810-860 per postseason from 2023-24, unexplained. | NBA Stats `synergyplaytypes` |
| Defensive matchups | 2016-17 partial (3,515 regular / 171 playoff pairs, flagged `suspect`); full from 2017-18. Playoffs need `PORound=0`. | NBA Stats `leagueseasonmatchups` |
| Playoffs (all families) | Probe with `--playoffs` | NBA Stats |
| Contracts | Current season and forward first. History depends on the §2.3 path. | Curated or licensed |
| Future pick obligations | Current plus 7 seasons | Curated ledger |

**Lesson for ingestion:** "non-null" is not "observed". Phase 2 loaders must treat zero-filled pre-coverage seasons as **missing**, using these first seasons. Otherwise a 2010-11 player looks like they took zero catch-and-shoot shots.

**Consequence for modelling.** Models that train across 2010–2026 can use tracking features only from 2013-14 on. We will either (a) train two model tiers (box-only for all seasons, box+tracking from 2013-14) or (b) use tracking features with explicit missingness indicators. We will not quietly drop seasons.

## 2.3 The contract-data problem (highest data risk)

Salary data drives the whole Trade Lab and Front Office. Unlike stats, no openly licensed source exists for it. Options, in order of preference:

1. **A licence** from Spotrac or a commercial provider. This is the cleanest path, but it may cost money.
2. **Curated ledger.** A hand-maintained `data/curated/contracts/<season>.csv`. Each row holds a player, the yearly salary schedule, guarantee status, option type and `source_url` (team press release, or a reputable report of the reported terms). This is about 450 active contracts, which is manageable for the current season. It's slow for history.
3. **User-entered assumptions.** The UI lets a user edit a contract, and the value is stored and shown as **assumed**.

**Decision (2026-11-26):** option 1 is closed, because Spotrac is paid and was rejected. Contracts come from option 2, the cited curated ledger, with option 3 for what-if edits in the UI.

**First team done (2026-11-26): Brooklyn Nets,** in `data/curated/contracts/bkn_2026-27.csv`, generated by `scripts/curation/nets_2026.py`. It holds 18 contracts on the 2026-27 roster. Every claim was checked against the full text of its cited page, not a search snippet.

**Finding: public reporting does not support exact payrolls.** Reports give length, headline value and options. Team releases say "terms of the deal were not released". Season-by-season salaries appear only on restricted aggregators.

- For 2026-27, a salary is reported for **3 of 17** Nets players under contract: Porter ≈ $40.8M (rounded), Ellis ≈ $9MM (rounded), Clowney $5,414,034 (exact).
- Rookie-scale figures in the press are estimates that assume 120% of scale, so they are excluded.
- Two-way contract lengths are never reported.

Exact salary matching and tax-line math therefore cannot be computed from the ledger alone. Any figure the cap engine uses beyond the ledger must come from an explicit, labelled assumption layer, kept separate from observed terms.

### 2.3.1 The salary assumption layer (built 2026-11-26)

The ledger holds only observed terms. `finance.salary_estimates` holds the best available **cap-hit** figure for each contract-season, rebuilt from the ledger by `swish estimates build` and never written back to it. Every estimate has a point value, a low-high range and a method:

| Method | Point | Range |
|---|---|---|
| `observed_exact` | Reported salary | None |
| `observed_rounded` | Reported salary ("$9MM") | ± half the rounding unit |
| `rookie_scale` | 120% of the slot's rookie scale (what first-rounders almost always sign for), from `data/curated/cba/rookie_scale.yaml` (2024-2026 drafts, every row checked against its published total) | 80-120% of scale (what the CBA allows) |
| `reported_total_split` | Reported total, minus seasons already estimated, split flat | Each season's extremes under the CBA's raise/decline limit (8% of year 1 per season; changes need not be equal, so the "tent" profiles bound it), plus the rounding of the headline total |
| `two_way_excluded` | $0: two-way contracts don't count against the cap. Also applied from NBA's roster status when a two-way's term wasn't reported. | None |

Declined option seasons get no estimate. Anything else is reported as **missing**, never guessed. `swish payroll --team BKN` sums the latest roster: observed vs assumed vs missing, the range, and where it sits against the cap, tax and aprons. A threshold is reported as unknown while any salary is missing, and as "uncertain" when the range crosses it. Payroll excludes dead money, cap holds and incentive bonuses, which aren't modelled yet.

**Coverage, 2026-27 (three teams researched):**

| Team | Contracts | Payroll estimate | Missing |
|---|---|---|---|
| Brooklyn | 18 | $160.8M ($144.9M-$166.0M) | none |
| Minnesota | 14 | $160.3M+ | Edwards, Hyland, Clark, Lyles |
| Denver | 14 | $136.5M+ | Jokić, Cam Johnson, Bagley, Tyus Jones, Diallo |

The biggest remaining gaps are max contracts whose value depended on conditions (All-NBA, cap growth) and minimum deals whose exact amount depends on years of service. Both have rule-based answers: the max-salary percentages and the minimum-salary scale. These are the next candidate assumption methods.

**Earlier status:** the curated pipeline is built: format and README in `data/curated/contracts/`, blocking and warning validators, and `swish curated validate|load`. The ledger is **empty**. No contract has been entered, because each row needs a citation and Spotrac's terms are still unreviewed. Cap parameters for 2023-24 → 2026-27 are loaded from `data/curated/cba/parameters.yaml`, with a source URL per value (28 official, 8 secondary). Historical contracts for backtesting go in a separate, smaller curated set, covering only the players involved in the backtested trades.

## 2.4 Phase 1 verification checklist

For each source marked *Verify* (and re-checked yearly for the *Use* sources):

- [ ] Read the current Terms of Use. Record the date, URL and relevant clause in `docs/sources/<source>.md`.
- [ ] Read `robots.txt` and record the disallowed paths.
- [ ] Look for an official API or bulk download, and prefer it if one exists.
- [ ] Record the rate limit we will apply. Our default is ≤ 1 request every 2–3 seconds, one connection.
- [ ] Decide `allowed_to_cache_raw: bool` and `allowed_for_tool_use: bool`.
- [ ] Get sign-off from the project owner. Adapters refuse to run unless `docs/sources/<source>.md` contains `status: approved`.

## 2.5 Sources consulted for this assessment

- Sports Reference: [Data Use](https://www.sports-reference.com/data_use.html), [Bot traffic](https://sportsreference.com/bot-traffic.html)
- nba_api: [PyPI](https://pypi.org/project/nba_api/1.1.10), community reports on blocked cloud IPs ([example](https://kiwix.lema.org/stackoverflow.com_en_all_2023-11/questions/73066785/nba-api-timeouts-when-run-with-github-workflow))
- hoopR / SportsDataverse: [GitHub](https://www.github.com/sportsdataverse/hoopR), [CRAN README](https://stat.ethz.ch/CRAN/web/packages/hoopR/readme/README.html)
- pbpstats: [docs](https://pbpstats.readthedocs.io/), [GitHub](https://www.github.com/dblackrun/pbpstats)
- Cap figures: [NBA PR 2025-26](https://pr.nba.com/nba-salary-cap-2025-26-season), [Hoops Rumors 2025-26](https://www.hoopsrumors.com/2025/06/salary-cap-tax-line-set-for-2025-26-nba-season.html), [NBA PR 2026-27](https://pr.nba.com/2026-27-salary-cap/)
