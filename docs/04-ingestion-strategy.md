# 4. Data Ingestion Strategy

## 4.1 Adapter contract

Every source is a subclass of one interface. Shared infrastructure handles HTTP, retries, rate limits, raw storage and provenance, so each adapter only declares *what* to fetch and *how* to parse it.

```python
class SourceAdapter(Protocol):
    source_key: ClassVar[str]  # 'nba_stats'
    policy: ClassVar[SourcePolicy]  # rate limit, cache permission, approval status

    def plan(self, partition: Partition) -> list[RequestSpec]: ...
    def parse(self, raw: RawPayload) -> dict[str, pd.DataFrame]: ...  # staging table -> frame
    def schemas(self) -> dict[str, pa.DataFrameModel]: ...  # Pandera schemas
```

The framework runs **plan → fetch → store raw → parse → validate → load staging → record run**:

```
RequestSpec ──► HttpClient (token bucket, tenacity retry, circuit breaker)
           ──► RawStore.put(sha256(body))  +  raw_meta.raw_payloads row
           ──► adapter.parse()  ──► Pandera validate  ──► staging upsert
           ──► raw_meta.ingestion_runs (status, counts, schema_hash, duration)
```

## 4.2 Reliability

| Concern | Mechanism |
|---|---|
| Rate limiting | A token bucket for each source, with defaults in `SourcePolicy` (NBA Stats: 1 request per 2.5 s with ±0.5 s jitter, concurrency 1). It is shared across processes through Redis, so parallel jobs can't add up to too much traffic. |
| Retries | `tenacity`: exponential backoff (base 4 s, cap 120 s, full jitter), max 5 attempts, only on timeouts, 429 and 5xx. A 4xx other than 429 is a hard failure. |
| Circuit breaker | After 10 failures in a row for a source, the adapter pauses for 30 minutes and marks the run `degraded`. The job stops, rather than pressing on against a block. |
| Bot protection | **If a request is blocked (403, challenge page, TLS rejection), we stop.** We don't rotate proxies, spoof fingerprints or solve challenges. The run is marked `blocked` and an alert goes out. |
| Schema drift | Each response's JSON key set is hashed. A new hash for an endpoint fails validation for that endpoint only, and the raw payload is still kept, so a parser fix can replay it without refetching. |
| Request caching | Requests are fingerprinted as `sha256(source, endpoint, sorted params)`. A **finalised** season partition is never fetched again unless forced. |
| Replays | `swish ingest replay --source nba_stats --since 2026-01-01` re-parses stored raw payloads without touching the network. |

## 4.3 Partitioning and incremental updates

- **Partition key:** `(season_id, season_type)` for season endpoints, `game_date` for game-level endpoints.
- **Finalisation:** a season partition is finalised 14 days after its last playoff game. Finalised partitions are immutable in the normal flow.
- **Watermarks:** `raw_meta.watermarks(source, endpoint, partition, last_success_at, last_game_date)`. The daily job fetches only games after the watermark, plus re-fetches the last 3 days to pick up stat corrections.
- **Upserts:** staging loads use `INSERT … ON CONFLICT (natural key) DO UPDATE` only when the incoming row's content hash differs. Every changed value writes a row to `raw_meta.data_quality_results` as `revision`. Stat corrections are tracked, never silently overwritten.

## 4.4 Identity resolution

1. **Anchor:** the NBA Stats `PERSON_ID` is the canonical anchor. Every SWISH `player_id` is created from an NBA Stats person first.
2. **Other providers** are matched by a deterministic ladder:
   1. An exact provider ID that's already mapped.
   2. Normalised name + birth date.
   3. Normalised name + draft year + overlapping team-season.
   4. Fuzzy name (Jaro-Winkler ≥ 0.93) + team-season overlap → **candidate only**.
3. Anything below step 3 goes to `ref.id_match_queue` for manual review. It is never merged automatically.
4. **Known traps** covered by unit tests: name changes (for example a player who changes legal name), Jr./Sr./II/III, players with the same name (more than one "Marcus Williams"), diacritics ("Dončić" → "doncic"), and two-way players with partial seasons.
5. **Teams:** a fixed, hand-written `franchise → team era` crosswalk covering every relocation and rename, with tests.

## 4.5 Data quality checks (on every load)

| Check | Example |
|---|---|
| Schema / type | `min ≥ 0`, `fgm ≤ fga`, `fg3m ≤ fgm` |
| Reconciliation | The sum of player points in a game equals the team's points. Season totals equal the sum of game logs, within rounding. |
| Cross-source agreement | NBA Stats vs SportsDataverse box scores: points, rebounds, assists and minutes must match within tolerance. Mismatches are flagged `conflicting`, and NBA Stats is preferred. |
| Coverage | Rows per season stay within the expected range (for example ~1,230 regular-season games, or fewer in shortened seasons such as 2011-12 and 2019-20). |
| Referential | Every `player_id` in a fact table is in `ref.players`. Every game references two valid team eras. |
| Contracts | Cap hit per season ≥ minimum salary for that experience level, and ≤ the max for that season. Team payroll matches the sum of contracts plus holds. |

Failed checks either **block the load** (for structural problems) or **flag rows** (for value problems). Results are kept in `raw_meta.data_quality_results` and shown on an internal data-health page.

## 4.6 Initial NBA Stats endpoint plan (Phase 2)

| Staging table | `nba_api` endpoint | Partition |
|---|---|---|
| `stg_nba_players` | `commonallplayers`, `commonplayerinfo` | one-off + daily diff |
| `stg_nba_player_career` | `playercareerstats` | per player |
| `stg_nba_player_season_base` / `_advanced` / `_misc` / `_scoring` / `_usage` | `leaguedashplayerstats` (MeasureType variants) | season × season_type |
| `stg_nba_player_shooting` | `leaguedashplayershotlocations`, `leaguedashplayerptshot` | season |
| `stg_nba_player_tracking` | `leaguedashptstats` (PtMeasureType: Drives, Passing, Possessions, CatchShoot, PullUpShot, Rebounding, Defense, SpeedDistance) | season, ≥ 2013-14 |
| `stg_nba_hustle` | `leaguehustlestatsplayer` | season, from probed first season |
| `stg_nba_player_defense` | `leaguedashptdefend`, `leagueseasonmatchups` | season |
| `stg_nba_game_logs` | `leaguegamelog` (P and T) | season |
| `stg_nba_pbp` | `playbyplayv3` | game |
| `stg_nba_team_season` | `leaguedashteamstats` | season |
| `stg_nba_player_movement` | NBA.com player-movement JSON (if confirmed in Phase 1) | daily |

**Request budget:** a full 2010–2026 backfill of the season-level endpoints is about 17 seasons × 2 types × ~25 endpoint variants ≈ 850 requests, or roughly 40 minutes at our rate. Play-by-play is ~21k games, which would take ~15 hours from NBA Stats. **So we backfill play-by-play from SportsDataverse releases (one bulk download per season)** and fetch only the current season from NBA Stats.

## 4.7 Curated sources

Some data has no permitted automated source, such as contracts, pick obligations, CBA parameters and some historical trades. It lives in `data/curated/` as CSV or YAML with a **required `source_url` column**, and goes through the same Pandera validation and identity resolution. Curated rows get `source_id = 'curated'` and the curator's commit hash as the `ingestion_run_id`. This keeps them as traceable as fetched data.

## 4.8 Source quirks found in the 2010–2026 backfill

Each of these turned up in real data, and each is handled explicitly and covered by a test.

| Quirk | Example | Handling |
|---|---|---|
| Pre-coverage seasons return **0, not null** | Catch-and-shoot FGA = 0 for every player before 2013-14 | Coverage counts non-zero values (`n_nonzero`). Loaders treat pre-coverage zeros as missing. |
| **Neutral-site games** list both teams as visitors (`@`) | Mexico City, Paris, and NBA Cup semifinals in Las Vegas (11 games, 2010–2026) | `games.is_neutral_site = true`, with no home/away team recorded rather than a guess. |
| **Cancelled game** still listed, with no result and 0 minutes | BOS–IND, 2013-04-16 (cancelled after the Boston Marathon bombing) | `games.was_played = false`. `games_per_team` counts only played games. |
| **Zero-minute game-log row** counted in logs but not in season GP | Markieff Morris, 2021-22 playoffs, game 0042100105 (0 min); season total GP = 1, logs = 2 | Kept as the source gives it; the reconciliation flag is listed as explained on the data-health page. |
| Season totals and game logs **disagree by a point** | 2022-23: one point attributed to Brandon Clarke in totals but to Tyus Jones in logs | Stored as reported. Flagged by `season_totals_equal_game_log_sums` (warning, not blocking). |
| A **0-minute appearance** counts as a game in logs but not in totals | 2021-22 playoffs: Markieff Morris, 2 log games vs 1 in totals | Same warning. |
| League-year eras overlap in franchise history | Charlotte "Hornets 1988–2026" overlaps "Bobcats 2004–2013" | Eras are built from game-log names, not from franchise-history year ranges. |
| A first season with data can be a **partial sample** | 2015-16 regular-season hustle: 147 players, at most 2 games each | The tracking loader measures completeness (tracked games ÷ box-score games, median over players). Below 50%, rows are flagged `suspect` and a `tracking_completeness` warning is recorded. |
