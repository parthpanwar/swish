# ADR 0001: Play-by-play and lineup stints from NBA Stats, not SportsDataverse

- **Status:** accepted (2026-11-26). Revisit if the owner approves SportsDataverse.
- **Context:** The blueprint (`docs/04-ingestion-strategy.md` §4.6) planned to backfill play-by-play
  from SportsDataverse releases (one download per season) because NBA Stats takes about one request
  per game (~21k games, ~15-19 hours). SportsDataverse's data is ESPN-derived, its source record
  (`docs/sources/sportsdataverse.md`) is still `pending_review`, and `HANDOFF.md` requires the
  owner's approval in chat before using it. ESPN direct is rejected.
- **Decision:** Load play-by-play from NBA Stats `playbyplayv3`, which is already approved for
  play-by-play and lineups (`docs/sources/nba_stats.md`). Build lineup stints ourselves
  (`swish.ingest.sources.nba_stats.pbp`) instead of the `pbpstats` package: `pbpstats` expects the
  older `playbyplayv2` format, and v3 substitution rows name the incoming player only in text.
  When period starters can't be inferred from the feed, fetch NBA Stats `gamerotation` for that
  game only.
- **Consequences:**
  - The backfill is long but resumable: per-game watermarks, newest games first, raw responses
    cached, and the ingester stops on a block instead of working around it.
  - The play-by-play is all one source, so there is no NBA Stats vs SportsDataverse cross-check
    (docs/04 §4.5 "cross-source agreement"). If SportsDataverse is approved later it can be added
    as a cross-check rather than a primary source.
  - Stint possessions are an Oliver **estimate** (FGA - OREB + TOV + 0.44 x FTA, averaged over
    both teams), labelled as such in the schema.
  - Validation: on a 2025-26 sample game, minutes per player from the inferred stints matched
    `gamerotation` exactly, and stint points summed to the box-score final.
