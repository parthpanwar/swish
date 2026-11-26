"""NBA.com player-movement feed -> assets.transactions / assets.transaction_assets.

The feed (stats.nba.com/js/data/playermovement/NBA_Player_Movement.json, from July 2015) has
one row per movement: type, date, NBA's description, the receiving/acting team and the player.
Rows of one trade share a ``GroupSort`` key. Trades list players only; picks and cash appear
as "draft consideration" / "cash considerations" rows without details, so pick terms come from
the curated pick ledger (owner decision 2026-11-26).
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from swish.db.models.assets import Transaction, TransactionAsset
from swish.db.upsert import upsert
from swish.ingest.errors import SchemaDriftError
from swish.ingest.transport import RequestSpec

ENDPOINT = "js/data/playermovement/NBA_Player_Movement.json"
SOURCE_URL = "https://stats.nba.com/" + ENDPOINT
TYPES = {
    "Trade": "trade", "Signing": "signing", "Waive": "waive",
    "ContractConverted": "conversion", "AwardOnWaivers": "waiver_claim",
}  # fmt: skip
_FROM = re.compile(r"\bfrom (?:the )?(?P<team>.+?)\.?\s*$")


def request() -> RequestSpec:
    return RequestSpec(ENDPOINT, {}, partition="all")


@dataclass
class Movement:
    group: str
    kind: str
    day: date
    team_id: int | None
    person_id: int | None
    description: str


def parse(doc: dict[str, Any]) -> list[Movement]:
    try:
        rows = doc["NBA_Player_Movement"]["rows"]
    except (KeyError, TypeError) as exc:
        raise SchemaDriftError(f"player movement: unexpected shape ({exc})") from exc
    out = []
    for r in rows:
        kind = TYPES.get(str(r.get("Transaction_Type")))
        if kind is None:
            raise SchemaDriftError(f"unknown transaction type {r.get('Transaction_Type')!r}")
        team = int(r["TEAM_ID"]) if r.get("TEAM_ID") else None
        person = int(r["PLAYER_ID"]) if r.get("PLAYER_ID") else None
        out.append(
            Movement(
                group=f"{r['Transaction_Type']}:{r['GroupSort']}",
                kind=kind,
                day=date.fromisoformat(str(r["TRANSACTION_DATE"])[:10]),
                team_id=team,
                person_id=person,
                description=str(r["TRANSACTION_DESCRIPTION"]).strip(),
            )
        )
    return out


@dataclass
class LoadReport:
    transactions: int = 0
    assets: int = 0
    unresolved_players: set[int] = field(default_factory=set)
    unparsed_from: int = 0


def team_names(session: Session) -> dict[str, int]:
    """Every team name used by a franchise (all eras) -> franchise_id."""
    rows = session.execute(text("SELECT DISTINCT name, franchise_id FROM ref.teams")).all()
    return {str(n).lower(): int(f) for n, f in rows}


def load(
    session: Session,
    movements: list[Movement],
    players: dict[str, int],
    franchises: dict[int, int],
    source_id: int,
    run_id: int | None,
) -> LoadReport:
    rep = LoadReport()
    names = team_names(session)
    groups: dict[str, list[Movement]] = defaultdict(list)
    for mv in movements:
        groups[mv.group].append(mv)
    prov = {"source_id": source_id, "ingestion_run_id": run_id, "quality_flag": "ok"}
    tx_rows = [
        {"source_key": g, "transaction_date": ms[0].day, "transaction_type": ms[0].kind,
         "source_url": SOURCE_URL, **prov}
        for g, ms in groups.items()
    ]  # fmt: skip
    upsert(
        session, Transaction.__table__, tx_rows, ["source_key"],
        ["transaction_date", "transaction_type", "source_url"],
    )  # fmt: skip
    ids = dict(session.execute(select(Transaction.source_key, Transaction.transaction_id)).all())
    session.execute(delete(TransactionAsset).where(TransactionAsset.transaction_id.in_(
        [ids[g] for g in groups])))  # fmt: skip
    asset_rows = []
    for g, ms in groups.items():
        for seq, mv in enumerate(ms, start=1):
            from_fid = None
            if mv.kind == "trade":
                m = _FROM.search(mv.description)
                from_fid = names.get(m.group("team").lower()) if m else None
                rep.unparsed_from += from_fid is None
            pid = players.get(str(mv.person_id)) if mv.person_id else None
            if mv.person_id and pid is None:
                rep.unresolved_players.add(mv.person_id)
            asset_rows.append(
                {
                    "transaction_id": ids[g], "seq": seq,
                    "to_franchise_id": franchises.get(mv.team_id) if mv.team_id else None,
                    "from_franchise_id": from_fid,
                    "asset_type": "player" if mv.person_id else "consideration",
                    "nba_person_id": mv.person_id, "player_id": pid,
                    "description": mv.description, **prov,
                }
            )  # fmt: skip
    upsert(
        session, TransactionAsset.__table__, asset_rows, ["transaction_id", "seq"],
        ["to_franchise_id", "from_franchise_id", "asset_type", "nba_person_id", "player_id",
         "description"],
    )  # fmt: skip
    rep.transactions, rep.assets = len(tx_rows), len(asset_rows)
    return rep
