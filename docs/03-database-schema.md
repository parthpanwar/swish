# 3. Database Schema and Entity-Relationship Design

## 3.1 Principles

1. **Surrogate SWISH IDs.** `player_id`, `team_id` and `franchise_id` are SWISH-owned integers. Provider IDs (NBA `PERSON_ID`, BBRef slug, ESPN id, Spotrac id) live in crosswalk tables. We never join on names.
2. **Franchise ≠ team-season.** The Seattle SuperSonics → OKC Thunder and New Jersey → Brooklyn Nets moves are one *franchise*, with a separate *team identity* for each era. `franchise_id` carries pick ownership and history, and **all stats tables reference `franchise_id`** (NBA's `TEAM_ID` follows a franchise through relocations). `ref.teams` holds the name and abbreviation for each era, built from the names the game logs actually use (merged over consecutive seasons). NBA's franchise-history year ranges overlap and have gaps (e.g. Charlotte Hornets 1988–2026 vs Bobcats 2004–2013), so they are not used for eras.
3. **Point-in-time.** Anything that changes over time (rosters, contracts, pick ownership, team eras) has a `valid_during daterange`. Overlap is blocked by an exclusion constraint (`EXCLUDE USING gist (entity WITH =, valid_during WITH &&)`). An "as of date D" query is `WHERE valid_during @> D`.
4. **Knowledge time vs event time.** For backtesting we also store `recorded_at`, the time SWISH (or the source) first knew the fact. Backtests filter on `recorded_at <= evaluation_date`, not only on event dates. This stops look-ahead leakage through later corrections.
5. **Provenance on every fact row.** `source_id`, `ingestion_run_id`, `ingested_at`, `quality_flag` (`ok | imputed | conflicting | suspect`).
6. **Wide typed tables per stat family**, plus a metric catalog. Typed columns keep queries and checks simple. The catalog records definitions and coverage.
7. **Splits are explicit.** Stat rows are keyed by `(player, season, season_type, franchise_id)`. The all-teams season total from NBA Stats is its own row with `franchise_id = NULL` (`is_multi_team_total = true` when the player was traded). Per-team rows are derived from game logs (`source = swish_derived`) and rebuilt on every load. It isn't summed at query time, because rate stats don't sum.

## 3.2 Postgres schemas

| Schema | Tables |
|---|---|
| `ref` | `sources`, `seasons`, `franchises`, `teams`, `players`, `player_id_map`, `team_id_map`, `metric_catalog`, `metric_coverage` |
| `raw_meta` | `ingestion_runs`, `raw_payloads`, `watermarks`, `data_quality_results` |
| `stats` | **Built:** `games` (regular, playoffs, play-in), `team_game_logs`, `player_game_logs`, `player_season_stats`, `player_advanced_metrics`, one table per tracking family (`player_tracking_drives`, `_passing`, `_possessions`, `_catch_shoot`, `_pull_up`, `_rebounding`, `_rim_defense`, `_speed_distance`), `player_hustle`, `player_shot_zones`, `pbp_events` (NBA Stats `playbyplayv3`), `lineup_stints` (built by SWISH from play-by-play; see ADR 0001), `player_play_types` (Synergy, per player-team), `defensive_matchups`. **Planned:** `team_season_stats`, `lineup_season_stats`, defensive matchups, play types |
| `finance` | **Built:** `cba_parameters` (one cited row per season × parameter), view `cba_seasons`, `player_contracts`, `contract_years` (observed terms only; salaries optional with precision), `rookie_scale`, `salary_estimates` (the labelled assumption layer). **Planned:** `team_salary_snapshots`, `cap_holds`, `exceptions_available`, dead money, salary-matching bands, max/min salary scales |
| `assets` | **Built:** `roster_snapshots` (who was on which team on each fetch date; two-way status from NBA). **Planned:** `team_rosters` (validity ranges derived from snapshots), `draft_picks`, `pick_protections`, `pick_ownership`, `draft_selections`, `transactions`, `transaction_assets`, `historical_trades` (view) |
| `features` | `player_season_features`, `team_season_features`, `feature_sets` |
| `ml` | `models`, `model_predictions`, `player_archetypes`, `archetype_definitions`, `player_similarity`, `player_valuations` |
| `sim` | `scenarios`, `simulation_runs`, `simulation_results`, `simulation_season_summaries` |

## 3.3 Entity-relationship diagram (core)

```mermaid
erDiagram
    FRANCHISES ||--o{ TEAMS : "has eras"
    TEAMS ||--o{ TEAM_ROSTERS : ""
    PLAYERS ||--o{ TEAM_ROSTERS : ""
    PLAYERS ||--o{ PLAYER_ID_MAP : "provider ids"
    SEASONS ||--o{ PLAYER_SEASON_STATS : ""
    PLAYERS ||--o{ PLAYER_SEASON_STATS : ""
    TEAMS ||--o{ PLAYER_SEASON_STATS : "nullable for TOT"
    PLAYERS ||--o{ PLAYER_GAME_LOGS : ""
    GAMES ||--o{ PLAYER_GAME_LOGS : ""
    GAMES ||--o{ LINEUP_STINTS : ""
    PLAYERS ||--o{ PLAYER_CONTRACTS : ""
    PLAYER_CONTRACTS ||--|{ CONTRACT_YEARS : "salary schedule"
    SEASONS ||--|| CBA_SEASONS : "cap params"
    FRANCHISES ||--o{ DRAFT_PICKS : "original owner"
    DRAFT_PICKS ||--o{ PICK_OWNERSHIP : "ownership history"
    DRAFT_PICKS ||--o{ PICK_PROTECTIONS : ""
    DRAFT_PICKS ||--o| DRAFT_SELECTIONS : "conveyed as"
    TRANSACTIONS ||--|{ TRANSACTION_ASSETS : ""
    TRANSACTION_ASSETS }o--o| PLAYERS : ""
    TRANSACTION_ASSETS }o--o| DRAFT_PICKS : ""
    PLAYERS ||--o{ PLAYER_SEASON_FEATURES : ""
    PLAYER_SEASON_FEATURES ||--o{ PLAYER_ARCHETYPES : ""
    MODELS ||--o{ MODEL_PREDICTIONS : ""
    MODELS ||--o{ PLAYER_ARCHETYPES : ""
    SCENARIOS ||--o{ SIMULATION_RUNS : ""
    SIMULATION_RUNS ||--o{ SIMULATION_RESULTS : ""
    INGESTION_RUNS ||--o{ RAW_PAYLOADS : ""
```

## 3.4 Key table definitions

Common provenance columns, written `…prov` below, are:
`source_id smallint FK, ingestion_run_id bigint FK, ingested_at timestamptz, quality_flag text`.

### ref

```sql
ref.players (
  player_id        serial PK,
  full_name        text NOT NULL,
  name_normalized  text NOT NULL,      -- unaccented, lowercased, suffix-stripped
  birth_date       date,
  height_in        numeric(4,1),
  weight_lb        smallint,
  draft_year       smallint, draft_round smallint, draft_number smallint,
  first_season_id  int, last_season_id int,
  …prov
)

ref.player_id_map (
  player_id     int FK,
  provider      text,                -- 'nba_stats','bbref','espn','spotrac','sportsdataverse'
  provider_key  text,
  match_method  text,                -- 'exact_id','name_dob','manual'
  match_confidence numeric(4,3),
  UNIQUE (provider, provider_key)   -- a provider ID always refers to the same person
)

ref.seasons (season_id int PK /* 2025 = 2025-26 */, label text, start_date date, end_date date,
             regular_season_games smallint, cba_version text)

ref.metric_catalog  (metric_key text PK, family text, definition text, unit text, formula_ref text, source_id)
ref.metric_coverage (metric_key FK, source_id FK, first_season_id int, last_season_id int,
                     pct_players_nonnull numeric, probed_at timestamptz)
```

### stats (example: one family; the other families follow the same pattern)

```sql
stats.player_season_stats (
  player_id int FK, season_id int FK, season_type text CHECK (season_type IN ('regular','playoffs')),
  franchise_id int FK NULL, is_multi_team_total bool,
  gp smallint, gs smallint, min numeric,
  fgm, fga, fg3m, fg3a, ftm, fta, oreb, dreb, ast, tov, stl, blk, pf, pts  numeric,
  plus_minus numeric,
  …prov,
  PRIMARY KEY (player_id, season_id, season_type, COALESCE(team_id, 0))  -- via unique index
)

stats.games (game_id text PK /* NBA game id */, season_id, season_type, game_date date,
             home_team_id, away_team_id, home_pts, away_pts, …prov)

stats.lineup_stints (game_id FK, stint_id int, team_id, period smallint,
                     start_sec int, end_sec int, player_ids int[5], opp_player_ids int[5],
                     possessions numeric, pts_for int, pts_against int, …prov)
```

`lineup_stints` is the input to our RAPM. It is built from NBA Stats play-by-play by SWISH's own stint builder (`swish.ingest.sources.nba_stats.pbp`, ADR 0001), not `pbpstats`, which expects the older v2 feed. As built, each stint is stored once per team (`franchise_id`, `opp_franchise_id`, `player_ids`, `opp_player_ids`), with FGA/FTA/OREB/TOV per side and an Oliver possession **estimate**; `lineup_source` records whether period starters came from the feed or from `gamerotation`.

### finance

```sql
finance.cba_seasons (
  season_id PK, cba_version text,
  salary_cap, tax_level, first_apron, second_apron, min_team_salary  bigint,
  non_taxpayer_mle, taxpayer_mle, room_mle, bae  bigint,
  matching_bands jsonb,    -- season-indexed salary-matching thresholds
  source_url text, verified_at date
)

finance.player_contracts (
  contract_id serial PK, player_id FK, signing_franchise_id FK,
  signed_date date, contract_type text,  -- 'rookie_scale','veteran','minimum','two_way','10_day','extension','rfa_offer_sheet'
  signed_via text,                        -- 'bird','early_bird','non_bird','mle','room','bae','minimum'
  trade_eligible_date date,
  recorded_at timestamptz, …prov
)

finance.contract_years (
  contract_id FK, season_id FK,
  base_salary bigint, cap_hit bigint,
  guaranteed_amount bigint, guarantee_date date,
  option_type text CHECK (option_type IN ('none','player','team','early_termination')),
  likely_bonus bigint, unlikely_bonus bigint, trade_kicker_pct numeric,
  PRIMARY KEY (contract_id, season_id)
)
```

### assets

```sql
assets.draft_picks (
  pick_id serial PK, draft_year smallint, round smallint,
  original_franchise_id FK,
  is_swap_right bool DEFAULT false,
  status text  -- 'future','conveyed','extinguished','converted'
)

assets.pick_protections (
  pick_id FK, draft_year smallint,
  protected_range int4range,             -- e.g. [1,11) top-10 protected
  if_protected text,                     -- 'rolls_to_next_year','converts_to_seconds','extinguished'
  rollover_pick_id int FK NULL,
  conditions jsonb                       -- "most favorable of X/Y", swap logic
)

assets.pick_ownership (pick_id FK, owner_franchise_id FK, valid_during daterange,
                       acquired_via_transaction_id FK, recorded_at, …prov)

assets.team_rosters (player_id FK, franchise_id FK, roster_status text /* standard, two_way, 10_day, inactive_list */,
                     valid_during daterange, …prov,
                     EXCLUDE USING gist (player_id WITH =, valid_during WITH &&))

assets.transactions (transaction_id serial PK, transaction_date date, type text /* trade, signing, waiver, release, draft, conversion */,
                     description text, source_url text, recorded_at, …prov)

assets.transaction_assets (transaction_id FK, from_franchise_id, to_franchise_id,
                           asset_type text /* player, pick, cash, rights, exception */,
                           player_id NULL, pick_id NULL, cash_amount NULL, notes)
```

`historical_trades` is a **view** that groups `transaction_assets` where `type = 'trade'`. That way trade data is never duplicated.

### ml and sim

```sql
ml.models (model_id serial PK, name text, version text, mlflow_run_id text,
           feature_set_version text, trained_through_season int, created_at, metrics jsonb, status text)

ml.model_predictions (model_id FK, player_id FK, as_of_date date, target text, horizon_seasons smallint,
                      p10 numeric, p50 numeric, p90 numeric, samples_ref text NULL,
                      PRIMARY KEY (model_id, player_id, as_of_date, target, horizon_seasons))

ml.player_archetypes (model_id FK, player_id FK, season_id FK, archetype_id smallint,
                      membership_prob numeric, -- soft GMM memberships, one row per archetype > 0.05
                      PRIMARY KEY (model_id, player_id, season_id, archetype_id))

ml.player_similarity (model_id FK, player_id, season_id, neighbor_player_id, neighbor_season_id,
                      rank smallint, distance numeric, group_contributions jsonb)

sim.scenarios (scenario_id uuid PK, franchise_id, created_by, base_as_of_date,
               user_assumptions jsonb, policy_config jsonb, created_at)
sim.simulation_runs (run_id uuid PK, scenario_id FK, n_iterations int, horizon_seasons int,
                     seed bigint, model_versions jsonb, started_at, finished_at)
sim.simulation_season_summaries (run_id FK, season_offset smallint,
                     wins_p10, wins_p50, wins_p90 numeric,
                     p_playoffs, p_conf_finals, p_finals, p_title numeric,
                     payroll_p50 bigint, avg_age numeric, asset_value_p50 numeric)
```

## 3.5 Indexing and size estimate

- About 7k players all-time, ~500 active. About 1.3k games per season. Player game logs total ~30k rows per season, or ~500k for 2010–2026. Lineup stints are ~60–80 per game, so ~1.5M rows for 2010–2026. Postgres handles this easily on one node, so no partitioning is needed at first.
- Indexes: `(season_id, player_id)` on every stats table, GiST on every `valid_during`, `(game_date)` on games, GIN on `player_ids` in `lineup_stints`.
- Similarity search happens in memory, since ~500 active and ~15k historical player-seasons is small. `pgvector` is only an option if we ever need ANN inside SQL.
