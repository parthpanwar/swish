---
source_key: sportsdataverse
status: pending_review
reviewed_by:
reviewed_on:
terms_url: https://github.com/sportsdataverse
allowed_to_cache_raw: true
allowed_for_tool_use: true
min_interval_seconds: 1.0
jitter_seconds: 0.2
max_concurrency: 1
timeout_seconds: 120
---
# SportsDataverse data releases (hoopR / sportsdataverse-data)

**Use:** bulk play-by-play and box-score backfill from 2002, and a cross-check against NBA Stats.

**Access:** versioned release assets on GitHub (Parquet/CSV). One download per season.

**Known constraints**
- The library code is openly licensed. The data is derived from ESPN, so redistributing it is
  governed by ESPN's terms. We store it locally for research and do not republish it.

**Review checklist (owner)**
- [ ] Confirm the current release repository and asset names.
- [ ] Read the repository licence and any data-use notes in the README.
- [ ] Set `status`.
