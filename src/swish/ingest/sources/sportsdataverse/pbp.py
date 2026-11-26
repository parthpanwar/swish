"""Bulk NBA Stats play-by-play from the SportsDataverse ``nba_stats_pbp`` release.

The files carry NBA Stats ``playbyplayv3`` fields (snake_case), one row per action, one file per
season, named by the season's **ending** year. On 2026-11-26 a comparison of 647 games against
our own ``playbyplayv3`` responses (2022-23 and 2010-11) found 0 differences in rows, ids,
types, clocks, players, teams, descriptions or scores. We use only the raw action fields and
build lineups with our own stint builder; the release's derived lineup columns are ignored.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from swish.ingest.fingerprint import request_fingerprint
from swish.ingest.framework import StoredPayload
from swish.ingest.rawstore import RawRef
from swish.ingest.sources.nba_stats.pbp import Action, parse_actions
from swish.ingest.transport import RequestSpec

SOURCE = "sportsdataverse"
RELEASE = "nba_stats_pbp"
URL = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/{release}/{name}"
LOCAL_DIR = Path("data/raw/sportsdataverse/nba_stats_pbp")
SEASON_TYPE_PREFIX = {"002": "regular", "004": "playoffs", "005": "playin"}

# release column -> playbyplayv3 key (what parse_actions reads)
COLUMNS = {
    "action_id": "actionId", "action_number": "actionNumber", "period": "period",
    "clock": "clock", "team_id": "teamId", "person_id": "personId",
    "player_name": "playerName", "player_name_i": "playerNameI", "location": "location",
    "action_type": "actionType", "sub_type": "subType", "description": "description",
    "is_field_goal": "isFieldGoal", "shot_result": "shotResult", "shot_value": "shotValue",
    "shot_distance": "shotDistance", "x_legacy": "xLegacy", "y_legacy": "yLegacy",
    "score_home": "scoreHome", "score_away": "scoreAway",
}  # fmt: skip


def file_name(season_id: int) -> str:
    return f"nba_play_by_play_{season_id + 1}.parquet"  # ending-year key


def payload(path: Path, season_id: int) -> StoredPayload:
    """A raw-payload record for a downloaded release file (kept where it is)."""
    body = path.read_bytes()
    endpoint = f"{RELEASE}/{path.name}"
    spec = RequestSpec(endpoint, {}, partition=str(season_id), expects_json=False)
    sha = hashlib.sha256(body).hexdigest()
    return StoredPayload(
        spec=spec,
        fingerprint=request_fingerprint(SOURCE, endpoint, {}),
        status=200,
        url=URL.format(release=RELEASE, name=path.name),
        body=body,
        raw_ref=RawRef(sha, path, len(body)),
        schema_hash=None,
        fetched_at=datetime.fromtimestamp(path.stat().st_mtime, UTC),
    )


def _clean(v: Any) -> Any:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if hasattr(v, "item"):
        return v.item()
    return v


def games(df: pd.DataFrame, wanted: set[str]) -> Iterator[tuple[str, list[Action]]]:
    """(game_id, actions) for the wanted games, in feed order."""
    df = df.assign(_gid=df["game_id"].astype(str).str.zfill(10))
    df = df[df["_gid"].isin(wanted)]
    missing = set(COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"release file missing columns {sorted(missing)}")
    for gid, g in df.sort_values(["_gid", "order_index"]).groupby("_gid", sort=False):
        rows = g[list(COLUMNS)].rename(columns=COLUMNS).to_dict("records")
        actions = [{k: _clean(v) for k, v in r.items()} for r in rows]
        yield str(gid), parse_actions({"game": {"gameId": gid, "actions": actions}})
