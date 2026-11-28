# Payroll corrections, 2026-11-28

An audit of all 30 team payrolls for 2026-27, from approved sources only. Spotrac was not used:
it refuses automated access (HTTP 402), even to its terms page; see `docs/sources/spotrac.md`.
Every figure below was read on the full Hoops Rumors page cited in the ledger row or dead-money
entry. The generated per-team audit is in `payroll-2026-27.md`.

## What changed

1. **Dead money was missing for every team.** `data/curated/cba/dead_money.yaml` was empty, so
   waived and stretched salaries never counted. It now holds 22 cited 2026-27 charges ($120.4M in
   all). The biggest: Memphis $40.6M (Caldwell-Pope buyout, Russell, Hawkins, Clayton, Peavy and
   others), Milwaukee $26.3M (Lillard stretch after set-off, Porter, Micic) and Phoenix $23.2M
   (Beal stretch, Little, Liddell).
   - Left out because no amount was stated: Klay Thompson (DAL buyout) and Dwight Powell (DAL).
   - Set-offs are applied only where reported (Lillard). Others may lower the stored charges.
2. **90 cited per-season salaries replace even splits and rule estimates.** They are kept in
   `scripts/curation/season_salaries.py` and applied by `_common.write`. The main source is Hoops
   Rumors' "NBA's Top 50 Highest-Paid Players For 2026/27" (base salaries; ranks 1-31 checked on
   two reads), plus the 2026-27 player-option decisions page and individual contract reports.
3. **Six contracts were stale or wrong for 2026-27.**
   - Trae Young, Austin Reaves and Draymond Green declined 2026-27 player options and re-signed.
     The old seasons are now marked `declined`; new contracts carry the cited 2026-27 salary.
   - Luka Dončić's 2026-27 salary on the top-50 list ($49,488,300) is not his old option
     ($48,967,380), so a newer Lakers contract covers the season. This is an inference, stated in
     the ledger notes; the extension page could not be read (the site refused connections).
   - Deandre Ayton's 2022 Suns contract and Khris Middleton's 2023 Bucks contract were listed one
     season longer than their own notes said, so both ran into 2026-27. Each is fixed, and their
     2026-27 contracts are added: Ayton's exercised Lakers option ($8,104,000) and Middleton's
     three-year, $17.6MM Wizards deal starting at $5,591,122.
4. **Kevin Porter Jr. (ORL) was missing.** His two-year minimum deal is added.
5. **Rookie-max point estimates moved from 30% to the 25% base** (the range stays 25-30%). Every
   2026-27 rookie-max salary checked sat at 25%. For example, Banchero's $41,240,250 is exactly 25%
   of the $164,961,000 cap.
6. **Code fixes found by the audit.**
   - The payroll query now skips declined option seasons. Before, the old contract hid the new one
     when the new contract's signing date was not reported.
   - The ledger validator no longer flags a declined season as an overlapping contract.
   - The Nets ledger script now uses the shared writer.

## Result

| | Before | After |
|---|---:|---:|
| Lines observed (exact or rounded) | 85 of 436 (19%) | 154 of 436 (35%) |
| Lines missing | 1 | 0 |
| Dead money counted | $0 | $120.4M |
| League total payroll estimate | $5,926M | $5,955M |

The biggest team changes were Memphis (+$41.8M), the Wizards (−$35.5M), the Lakers (+$32.5M),
Milwaukee (+$29.0M), Phoenix (+$24.1M) and Orlando (−$15.6M).

## Still open

- 114 contracts still use an even split of the reported total. 85 rookie-scale lines still assume
  120% of scale (published rookie scale is an estimate). Players not reached are listed in the scratch research
  notes; Hoops Rumors started refusing connections after about 200 reads, so the rest is for a
  later pass.
- Ranks 32-50 of the top-50 list did not come through in the fetch.
- No 2026-27 team-option or early-termination decisions page was found.
