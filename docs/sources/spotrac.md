---
source_key: spotrac
status: rejected
reviewed_by: project owner (decided in chat)
reviewed_on: 2026-11-26
terms_url: https://www.spotrac.com/
allowed_to_cache_raw: false
allowed_for_tool_use: false
min_interval_seconds: 10
---
# Spotrac

**Rejected (2026-11-26).** The project owner reviewed Spotrac: its data is a paid product, and a
licence is not an option for this project. No automated access, and Spotrac data must not be
copied into the curated ledger.

Contracts come from the curated ledger instead (`curated.md`, `data/curated/contracts/`). Each row
cites a team release or a reputable public report of the terms.

## Review, 2026-11-28

The owner offered to lift the rejection, on condition that Spotrac's terms allow this use. The terms
could not be checked: `https://www.spotrac.com/terms-of-use` and `https://www.spotrac.com/robots.txt`
both answer automated requests with **HTTP 402 Payment Required**. The site refuses automated
access outright, even to its terms page and robots file, and SWISH does not bypass a site's blocking.

The status stays `rejected`. To revisit it, the owner reads the terms in their own browser. Approval
needs both (a) terms that permit use in a tool like this and (b) an access route Spotrac permits (for
example, a licence or a data export).
