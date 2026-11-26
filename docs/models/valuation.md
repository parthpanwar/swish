# Model card: Valuation basis v1 (replacement level, value by pick slot)

**Status:** `experimental` (2026-11-26). It isn't stored in the database yet.
- **Code:** `src/swish/models/valuation/basis.py`
- **Run:** `uv run python -m research.experiments.valuation_basis`
- **Report:** `research/reports/valuation_basis.json`

This is the first piece of `docs/05` §5.6. Items 1 and 6 are partly covered. Contract surplus (item 3) needs the market value curve, which comes next.

## Unit: points above replacement (PAR)

PAR = (SWISH-RAPM net − replacement net) × possessions ÷ 100. That's impact points versus a freely available player. SWISH doesn't convert to wins: a points-per-win constant would need its own derivation from team results, and isn't assumed.

## Replacement level (§5.6.1)

The possession-weighted mean RAPM net (production model 3) of the players the market prices as freely available:
- 2026-27 contracts estimated at the minimum scale
- two-way players on the latest roster snapshot

Each uses their most recent rated season.

**Result:** **−0.58 per 100 possessions** (SE 0.19, 134 players).

## Value by pick slot (§5.6.6, basketball value only)

**Sample:** picks 1-60 in the 2012 to 2021 drafts, whose first four seasons are all rated: 546 picks.

**Outcome:** PAR summed over seasons draft year to draft year + 3. A season with no rating counts as 0, since those minutes went to a replacement player. The curve is a decreasing isotonic fit.

| Slots | n | Mean PAR (4 yrs) | p10 | Median | p90 | Share positive |
|---|---|---|---|---|---|---|
| 1-3 | 30 | 201 | −135 | 204 | 649 | 70% |
| 4-10 | 70 | 53 | −173 | 2 | 372 | 51% |
| 11-20 | 100 | 23 | −116 | −16 | 221 | 44% |
| 21-30 | 98 | 22 | −115 | −18 | 225 | 40% |
| 31-45 | 138 | 6 | −85 | −18 | 135 | 29% |
| 46-60 | 110 | −16 | −71 | −11 | 9 | 12% |

**Reading it:**
- **Few picks dominate:** the distribution is very skewed. The mean comes from a few hits: Jokić at 41 and Green at 35 sit among the top outcomes.
- **Late firsts vs early seconds:** after the top 10, the late first round and the early second round are close on four-year basketball value.
- **Rookie-scale surplus:** the slot's cheap contract isn't counted here yet; it widens the late-first vs second-round gap. It needs the market value curve.

## Limitations

- **Missing never-played draftees:** 54 of the 600 picks aren't in `ref.players`; NBA's player list mostly omits draftees who never played. They should count as 0 PAR, so late-pick means are slightly high.
- **Replacement level is from 2025-26 data,** applied to every season.
- **RAPM noise:** a low-possession season adds mostly noise.
- **No protections or slot probabilities yet.** A traded pick's value needs P(slot), from the original team's projected record and lottery odds. That's Phase 4 work.
