---
source_key: nba_stats
status: approved              # approved | rejected | pending_review — set by the project owner
reviewed_by: project owner (approved in chat)
reviewed_on: 2026-11-25
terms_url: https://www.nba.com/termsofuse
allowed_to_cache_raw: true
allowed_for_tool_use: true    # personal, non-commercial research use
min_interval_seconds: 2.5
jitter_seconds: 0.5
max_concurrency: 1
timeout_seconds: 30
---
# NBA Stats (stats.nba.com) via nba_api

**Use:** primary source for player/team season stats, tracking, hustle, shot locations, game logs,
play-by-play and lineups.

**Access:** undocumented JSON endpoints, called through `nba_api`'s own HTTP layer
(`swish.ingest.sources.nba_stats.transport`). SWISH adds rate limiting, retries and block detection.

**Known constraints**
- Endpoints are undocumented and change without notice; schema drift is detected per response.
- Community reports say datacentre/cloud IPs are blocked. Run ingestion from a local machine.
  CI never calls this source.
- If a request is blocked, ingestion stops. We do not use proxies or alter fingerprints to get around it.

**Review checklist (owner)**
- [ ] Read the current NBA.com Terms of Use; record the relevant clause and date here.
- [ ] Read https://stats.nba.com/robots.txt and https://www.nba.com/robots.txt; note disallowed paths.
- [ ] Confirm personal/non-commercial research use is acceptable for this project.
- [ ] Confirm caching raw responses locally is acceptable.
- [ ] Set `status: approved` (or `rejected`), `reviewed_by`, `reviewed_on`.

**Approval note (2026-11-25):** approved by the project owner in chat for personal, non-commercial
research use with local raw caching. Re-review before any commercial use.
