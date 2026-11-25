"""Batched Postgres upserts that report how many rows were inserted vs actually changed."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, cast

from sqlalchemy import ColumnElement, FromClause, Table, or_, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

MAX_PARAMS = 30_000  # stay well below Postgres's 65,535 bind-parameter cap


@dataclass
class UpsertResult:
    inserted: int = 0
    updated: int = 0  # existing rows whose values changed (revisions)

    def __iadd__(self, other: UpsertResult) -> UpsertResult:
        self.inserted += other.inserted
        self.updated += other.updated
        return self


def upsert(
    session: Session,
    target: Table | FromClause,
    rows: Sequence[dict[str, Any]],
    conflict: Sequence[str | ColumnElement[Any]],
    update_cols: Sequence[str],
) -> UpsertResult:
    """Insert rows; on conflict update ``update_cols`` only where a value differs.

    Unchanged rows are not touched, so ``updated`` counts genuine revisions from the source.
    """
    table = cast(Table, target)  # mapped classes expose __table__ typed as FromClause
    result = UpsertResult()
    if not rows:
        return result
    width = max(len(r) for r in rows)
    batch = max(1, MAX_PARAMS // width)
    for start in range(0, len(rows), batch):
        stmt = insert(table).values(list(rows[start : start + batch]))
        changed = or_(*(table.c[c].is_distinct_from(stmt.excluded[c]) for c in update_cols))
        returning = stmt.on_conflict_do_update(
            index_elements=list(conflict),
            set_={c: stmt.excluded[c] for c in update_cols},
            where=changed,
        ).returning(text("(xmax = 0) AS inserted"))
        for (was_insert,) in session.execute(returning):
            if was_insert:
                result.inserted += 1
            else:
                result.updated += 1
    return result
