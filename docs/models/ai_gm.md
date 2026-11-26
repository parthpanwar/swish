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

## Limitations

- **Sample size:** 20 questions; the blueprint asks for about 100. With 0 failures in 20, the < 1% target isn't yet established statistically.
- **Grounding checks provenance, not reasoning.** A grounded answer can still draw a wrong conclusion. Accuracy is measured separately.
- **Repairs are common:** 30% of answers needed a rewrite, which adds latency.
- **Prose quality:** answers sometimes repeat instructions or are wordy.
- **Privacy:** on AI Studio's free tier, Google may use prompts to improve its models. Only public NBA data and SWISH outputs are sent.
