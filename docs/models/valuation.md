# Model card: Valuation basis v1 (replacement level, value by pick slot)

**Status:** `experimental` (2026-11-26). It isn't stored in the database yet.
- **Code:** `src/swish/models/valuation/basis.py`
- **Run:** `uv run python -m research.experiments.valuation_basis`
- **Report:** `research/reports/valuation_basis.json`

This is the first piece of `docs/05` §5.6. Items 1, 3 and 6 are partly covered.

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

## Market value curve and contract surplus (§5.6.3)

**Code:** `src/swish/models/valuation/market.py`. **Store:** `uv run swish ml surplus` writes `ml.contract_surplus` (model_id 6, status `candidate`). **Report:** `research/reports/valuation_market.json`.

**Expected PAR at signing:** the latest RAPM net (rate) × average possessions over the last three rated seasons (availability). Using one season's possessions zeroed out stars who missed most of a season (Tatum, Davis, Embiid), so it was replaced.

**Curve:** first-year salary as a share of that season's cap, against expected PAR. It's fitted on the **109 open-market signings** in the ledger: veteran contracts and offer sheets, excluding minimum deals, rookie scale, extensions and two-way contracts; first seasons 2023-24 to 2026-27. The fit is increasing isotonic regression, clipped at the observed top.

**Fit check (5-fold cross-validation):** MAE 0.044 of cap vs 0.055 for a flat mean (Spearman 0.55).

**Curve values:** 5.6% of cap at 0 PAR, 11% at 100, 24% at 200, 35% (the supermax tier) from about 300.

**Surplus** = curve share × that season's cap − salary estimate. The low/high range carries only the salary estimate's range. For 2026-27, 391 contract-seasons are valued:
- **Largest surplus:** Wembanyama (+$41M), Knueppel, White, Amen Thompson, Reaves, Gilgeous-Alexander. These are rookie-scale stars and underpaid role players.
- **Most negative:** max contracts whose impact rating trails the salary: Davis, Embiid, Morant, Brown, Tatum, George.

**Surplus limitations:**
- **No aging:** PAR is held constant across remaining seasons. Plugging in the multi-season projection is next.
- **Small, uneven sample:** 109 signings, mostly Bird re-signings. Bird deals include a team's premium for keeping its own player.
- **Max-contract ceiling:** treated as a flat top, not as censoring.
- **RAPM coverage:** players without a RAPM rating (about 10% of contract-seasons) get no surplus.
- **Not validated against outcomes.** It stays `candidate` until a later season's re-signings can test it.

## v2: age-aware expected PAR and team timelines (2026-11-27)

**Expected PAR** (`expected.py`) is an OLS fit of mean PAR over the next two seasons on raw PAR, age, age² and raw × age:
- **Data:** fitted on seasons ≤ 2019; validation 2020-21; test 2022-23, opened once.
- **Validation RMSE:** 44.7, vs 47.2 for raw PAR and 47.5 for a single shrink factor.
- **Test RMSE:** 43.2, vs 47.0 for raw PAR and 44.3 for a single shrink factor.
- **Age effect:** a young player is expected to improve on his current level, an older one to decline.

**Contract surplus v2** (`ml.contract_surplus`, model_id 7):
- **Inputs:** the market curve is refitted on expected PAR at signing, and surplus uses expected PAR now. The curve's CV error is about the same as v1 (0.045 vs 0.044 of cap).
- **Bargains:** Knueppel, Amen Thompson, Wembanyama, Edgecombe.
- **Most overpaid:** Davis, Curry, Embiid, Brown, Morant.

**Team timelines for trade search** (`market.values_now_future`, `trade/optimize.py`):
- **Weights:** each team values a player as alpha × surplus now + (1 − alpha) × surplus two seasons out. Alpha = 0.2 + 0.6 × P(playoffs) from the latest season simulation, so contenders lean on now and rebuilders on later.
- **Two seasons out:** chain the model: expected PAR first, then project again from age + 2. Valued in this season's cap dollars (a labelled simplification; future caps aren't curated).
- **Effect:** trades that help both sides now exist. The CP-SAT model also encodes the second-apron aggregation ban (row H); without it, packages for teams over the second apron failed the full rules check.

## Limitations

- **Missing never-played draftees:** 54 of the 600 picks aren't in `ref.players`; NBA's player list mostly omits draftees who never played. They should count as 0 PAR, so late-pick means are slightly high.
- **Replacement level is from 2025-26 data,** applied to every season.
- **RAPM noise:** a low-possession season adds mostly noise.
- **No protections or slot probabilities yet.** A traded pick's value needs P(slot), from the original team's projected record and lottery odds. That's Phase 4 work.
