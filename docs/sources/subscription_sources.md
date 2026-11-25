---
source_key: subscription_sources
status: rejected
reviewed_by: blueprint
reviewed_on: 2026-11-25
allowed_to_cache_raw: false
allowed_for_tool_use: false
---
# Subscription and reference-only sources

| Source | Decision |
|---|---|
| Dunks & Threes (EPM) | Paid product. Not ingested. SWISH builds its own impact metric (SWISH-RAPM). |
| Cleaning the Glass | Paid product, no redistribution. Not ingested. Garbage-time filtering is rebuilt from play-by-play. |
| BBall Index | Paid product. Not ingested. Published methodology articles may be cited as research. |
| Fanspo | No public API. Used by hand to cross-check the curated pick ledger. |
| Thinking Basketball | Articles and video, not a dataset. Cited as research. |

If the project owner holds a licence that permits this use, a source can get its own record and an
adapter that is off by default.
