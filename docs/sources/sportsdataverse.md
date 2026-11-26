---
source_key: sportsdataverse
status: approved
reviewed_by: project owner (approved in chat)
reviewed_on: 2026-11-26
terms_url: https://github.com/sportsdataverse/sportsdataverse-data
allowed_to_cache_raw: true
allowed_for_tool_use: true
min_interval_seconds: 1.0
jitter_seconds: 0.2
max_concurrency: 1
timeout_seconds: 120
---
# SportsDataverse data releases

**Use:** bulk season files as a faster route to data we otherwise fetch game by game, and as a cross-check against our own NBA Stats loads.

**Access:** versioned release assets on GitHub (Parquet/CSV), one file per season, plain public URLs with no key, for example `https://github.com/sportsdataverse/sportsdataverse-data/releases/download/nba_stats_pbp/nba_play_by_play_2025.parquet`.

**What the releases contain (checked 2026-11-26 against the GitHub API and release notes):**
- `nba_stats_*` tags, such as `nba_stats_pbp`, `nba_stats_game_lineups`, `nba_stats_possessions` and `nba_stats_synergy`. These are **NBA Stats (stats.nba.com) data**: the project captures the official endpoints from a residential connection, then publishes per-season files. The `nba_stats_pbp` release notes say 30 seasons, 1997–2026. **Season key = the season's ENDING year** (`2025` = 2024-25), since a re-key on 2026-08-13.
- `espn_nba_*` tags: ESPN-derived data (play-by-play, box scores, rosters). ESPN direct remains rejected for SWISH; use these only as a cross-check, with care.
- `nba_crosswalk`: an ESPN ↔ NBA ID mapping.

**Licence and terms (as read 2026-11-26):**
- `sportsdataverse/sportsdataverse-data` (the release repo): GitHub reports **MIT**.
- `sportsdataverse/hoopR-nba-data`: `LICENSE.md` is **CC BY 4.0**. Attribution is required, and we give it here and in any published methodology.
- The `nba_stats_*` data originates from NBA Stats, so NBA's terms still govern it, the same as our approved `nba_stats` source. Personal, non-commercial research use with local caching, no republishing.

**Owner approval (2026-11-26):** approved in chat ("you can use SportsDataverse as it is free to use").

**Rules for use in SWISH:**
- Rows loaded from these files get `source_id` = `sportsdataverse` (provenance stays honest), even when the data originated at NBA Stats.
- Before trusting a release for a season, cross-check a sample of games against our own NBA Stats loads.
- File downloads are confirmed with the owner (file names and total size).
