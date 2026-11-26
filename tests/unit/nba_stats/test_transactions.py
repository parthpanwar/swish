"""Player-movement feed parsing (synthetic, response-shaped rows)."""

from __future__ import annotations

from datetime import date

import pytest

from swish.ingest.errors import SchemaDriftError
from swish.ingest.sources.nba_stats import transactions as tx


def doc(*rows: dict[str, object]) -> dict[str, object]:
    return {"NBA_Player_Movement": {"rows": list(rows)}}


def row(**kw: object) -> dict[str, object]:
    base: dict[str, object] = {
        "Transaction_Type": "Trade", "TRANSACTION_DATE": "2026-02-01T00:00:00",
        "TRANSACTION_DESCRIPTION": "Alpha Team received guard Some One from Beta Team.",
        "TEAM_ID": 100.0, "PLAYER_ID": 7.0, "GroupSort": "Trade 1",
    }  # fmt: skip
    base.update(kw)
    return base


def test_parse_groups_and_types() -> None:
    ms = tx.parse(
        doc(
            row(),
            row(
                PLAYER_ID=0.0,
                TRANSACTION_DESCRIPTION="Beta Team received draft consideration from Alpha Team.",
            ),
        )
    )
    assert [m.group for m in ms] == ["Trade:Trade 1", "Trade:Trade 1"]
    assert ms[0].kind == "trade" and ms[0].day == date(2026, 2, 1) and ms[0].person_id == 7
    assert ms[1].person_id is None  # consideration row: no player


def test_unknown_type_is_schema_drift() -> None:
    with pytest.raises(SchemaDriftError):
        tx.parse(doc(row(Transaction_Type="Teleport")))


def test_from_team_pattern() -> None:
    m = tx._FROM.search(
        "Oklahoma City Thunder received guard Nique Clifford from Sacramento Kings."
    )
    assert m is not None and m.group("team") == "Sacramento Kings"
