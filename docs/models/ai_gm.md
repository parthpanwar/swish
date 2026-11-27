# Card: AI General Manager (Phase 6)

**Status:** working, evaluated 2026-11-27 (20 questions).
- **Code:** `src/swish/gm/` (`tools.py`, `grounding.py`, `agent.py`)
- **Surfaces:** `POST /gm/ask`, `swish gm ask "..."`, `/gm` page
- **Evaluation:** `uv run python -m research.experiments.gm_eval`; report `research/reports/gm_eval.json`

## How it works

**Model:** Google Gemini through the owner's AI Studio key. The key is `SWISH_GEMINI_API_KEY` or `GEMINI_API_KEY`, kept in env or the git-ignored `.env`, never in code.
- **Main model:** `gemini-3.8-flash` (`SWISH_GEMINI_MODEL`).
- **Fallbacks:** `gemini-3.5-flash-lite`, then `gemini-3.1-flash-lite` (`SWISH_GEMINI_FALLBACK_MODELS`). They're used after two retries on 429/5xx overload. The model that actually answered is reported.

**Tools only (10):**
- payrolls and cap space, sortable;
- player search and profile;
- undervaluation;
- contract surplus;
- season outlook, sortable;
- franchise outlook;
- trade evaluation;
- trade search.

**Grounding validator:**
- **Numbers:** every number, season and real player name in the answer must match that turn's tool results (or the question). Money in $M, percentages and rounding are accepted within the printed precision.
- **Labels:** statistical labels such as "90th percentile" or "80% band" aren't treated as data.
- **On failure:** one repair round. If it still fails, the ungrounded sentences are removed, with a note.

**Answer format:** recommendation, evidence (each number's kind), confidence, limitations.

## Evaluation

| Run (2026-11-27) | Accuracy | Grounding failure rate (final answers) | Repair round needed | Tool calls / question | Seconds / question |
|---|---|---|---|---|---|
| First full run | 19/20 | 10% (2/20) | 45% | 1.6 | 38 |
| After fixes | **20/20** | **0%** | 30% | 1.6 | 22 |

**Fixes between runs:**
- **Statistical labels:** "90th percentile" had been flagged as an ungrounded number.
- **Sorting:** `season_outlook` and `list_teams` gained `sort_by`/`ascending`/`limit`, because the model misread a 30-row table and named Milwaukee instead of Sacramento as the team with the fewest projected wins.

**Model used:** every question was answered by the lite fallbacks (3.5- and 3.1-flash-lite). `gemini-3.8-flash` returned "503 high demand" throughout the evaluation.

**48-question run (2026-11-27):**
- **Correct:** 46/48 (95.8%), with no overload errors after one retry.
- **Grounding failure rate:** 2.1% (1/48, a stray "2026"); the < 1% target isn't met yet.
- **Misses:**
  - The Spurs' title odds: it answered "top contender" without the number.
  - The Rockets' title odds: it gave 10.5% against an expected 10.4%. That's likely a rounding mismatch in the check; the value itself is grounded.

**98-question run (2026-11-27, after fixes):**
- **Correct by the strict check:** 95/98 (96.9%), no errors.
- **Grounding failure rate:** 1.0% (1/98). The target is < 1%, so it's at the line, not under it. The unbacked token was a stray "2027" in a Brooklyn wins answer.
- **Misses:**
  - Two are the check's fault: the GM answered 20.35% and 26.67%, which are correct to more decimals than the expected strings list.
  - One is real: for "What pick was Nikola Jokić?" the GM said it had no draft data instead of using `search_players` and `player_profile`, which have it.
- **Repairs and speed:** 19% needed a repair round; 22.8 s per question; answered by the lite fallbacks (3.8-flash overloaded).

**98-question run after the fixes (2026-11-27):**
- **Answered:** 82 of 98; all 82 correct, including the Jokić draft slot.
- **Not answered:** the last 16, because every Gemini model (3.8-flash, 3.5-flash-lite, 3.1-flash-lite) was overloaded. That's an outside outage; those questions weren't attempted, not wrong.
- **Grounding:** 1 of 82 (1.2%). The five-season outlook wrote season ids as labels ("2027-28"). The checker now accepts a label whose starting year is a season id in the tool results (tested), which would have passed that answer.
- **Not yet shown:** < 1% on a full run with every question answered.

## Limitations

- **Sample size:** 20 questions; the blueprint asks for about 100. With 0 failures in 20, the < 1% target isn't yet established statistically.
- **Grounding checks provenance, not reasoning.** A grounded answer can still draw a wrong conclusion. Accuracy is measured separately.
- **Repairs are common:** 30% of answers needed a rewrite, which adds latency.
- **Prose quality:** answers sometimes repeat instructions or are wordy.
- **Privacy:** on AI Studio's free tier, Google may use prompts to improve its models. Only public NBA data and SWISH outputs are sent.
