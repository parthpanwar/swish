---
source_key: curated
status: approved
reviewed_by: blueprint
reviewed_on: 2026-11-25
allowed_to_cache_raw: true
allowed_for_tool_use: true
min_interval_seconds: 0
jitter_seconds: 0
---
# Curated files (`data/curated/`)

Hand-maintained CSV/YAML for data with no permitted automated source: contracts, future pick
obligations, CBA parameters, some historical trades. **Every row must carry a `source_url`**
(league release, team press release, or a reputable report of the terms), and goes through the
same validation as fetched data.
