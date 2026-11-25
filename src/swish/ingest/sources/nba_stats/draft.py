"""``drafthistory`` -> draft year, round and pick on ``ref.players`` (one request, all drafts)."""

from __future__ import annotations

from typing import Any

from nba_api.stats.endpoints import drafthistory
from sqlalchemy import select
from sqlalchemy.orm import Session

from swish.db.models.ref import Player, PlayerIdMap
from swish.ingest.sources.nba_stats.resultsets import parse_result_sets, require_columns
from swish.ingest.sources.nba_stats.season import as_int, clean
from swish.ingest.sources.nba_stats.transport import endpoint_request
from swish.ingest.transport import RequestSpec


def request() -> RequestSpec:
    endpoint, params = endpoint_request(drafthistory.DraftHistory)
    return RequestSpec(endpoint, params, partition="all")


def load(session: Session, doc: dict[str, Any], run_id: int | None) -> tuple[int, int, int]:
    """Returns (updated, unchanged, not in ref.players). A person drafted more than once (an
    early-era re-draft) keeps their latest draft."""
    df = parse_result_sets(doc)["DraftHistory"]
    require_columns(df, {"PERSON_ID", "SEASON", "ROUND_NUMBER", "OVERALL_PICK"}, "drafthistory")
    df = df.sort_values("SEASON").drop_duplicates("PERSON_ID", keep="last")
    ids = {
        k: v
        for k, v in session.execute(
            select(PlayerIdMap.provider_key, PlayerIdMap.player_id).where(
                PlayerIdMap.provider == "nba_stats"
            )
        )
    }
    updated = unchanged = missing = 0
    for r in df.itertuples(index=False):
        pid = ids.get(str(as_int(r.PERSON_ID)))
        if pid is None:
            missing += 1  # drafted but never appeared in an NBA game, so not in ref.players
            continue
        player = session.get_one(Player, pid)
        new = (as_int(r.SEASON), clean(r.ROUND_NUMBER), clean(r.OVERALL_PICK))
        if (player.draft_year, player.draft_round, player.draft_number) == new:
            unchanged += 1
            continue
        player.draft_year, player.draft_round, player.draft_number = new
        player.ingestion_run_id = run_id
        updated += 1
    session.flush()
    return updated, unchanged, missing
