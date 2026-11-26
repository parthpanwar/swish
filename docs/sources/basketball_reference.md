---
source_key: basketball_reference
status: rejected
reviewed_by: blueprint
reviewed_on: 2026-11-25
terms_url: https://www.sports-reference.com/data_use.html
allowed_to_cache_raw: false
allowed_for_tool_use: false
---
# Basketball Reference (Sports Reference)

**Rejected for automated ingestion.** Sports Reference's data-use page says scraped data should
not be used to build websites or tools, or to train generative AI models, without permission. It
rate-limits bot traffic (blocks reset after 24 hours) and offers paid licences.

SWISH is a tool, so this falls inside the restriction. Allowed: a human looking things up to
spot-check our data. Revisit only with a licence.

**Re-checked 2026-11-26** (owner asked whether it could be used): the Sports Reference data-use page (read in a browser; automated fetches return HTTP 403) restricts using site data to build competing databases or services, and any use for training, prompting or supporting machine-learning models. SWISH does both, so it stays rejected. Custom data requests start at $5,000.
