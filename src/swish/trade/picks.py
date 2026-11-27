"""Current draft-pick ownership, derived from the cited pick movements (``assets.pick_movements``).

A pick's identity is (draft year, round, original team). For every 2027-2033 pick of every
current team:
1. **Collect movements of that pick:**
   - explicit: the movement names the original team (``original``);
   - assumed own: the movement names neither an original team nor a condition, has a year and
     round, and the sending team is the original team ("2028 first-round pick" sent by its own
     team). This is labelled ``assumed_own``, because a team can also send a pick it got
     earlier.
2. **Holder** = the receiving team of the latest movement; with no movement, the original team.
3. **Chain check:** each movement's sender must be the previous holder. If not, the pick is
   flagged ``inconsistent`` (a trade the ledger doesn't have, or an assumption that's wrong).

**Kept out of simple ownership and listed separately:**
- **Swaps:** a swap right isn't ownership.
- **Composite picks:** "least favorable of CLE, MIN and UTA", "best of", "more favorable",
  "second-best", "whichever is better" and similar resolve only at the draft.
- **Unresolved movements:** no year, round, or identifiable original team. The page didn't say.

**Status values:**
- ``own_no_trade``: no recorded movement since July 2021 (the ledger's coverage).
- ``traded``: the chain is consistent.
- ``inconsistent``: see the chain check.
- Plus a ``protection`` note copied verbatim from the latest movement when it states terms.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

COMPOSITE = re.compile(
    r"least favorable|most favorable|more favorable|less favorable|best of|second-best|"
    r"second-most favorable|whichever is better|highest .* from|least-favorable|from [A-Z]+ or",
    re.IGNORECASE,
)
YEARS = range(2027, 2034)


@dataclass
class Move:
    movement_id: int
    day: date | None
    year: int | None
    round: int | None
    swap: bool
    original: str | None
    frm: str | None
    to: str
    description: str
    protection: str | None
    quantity: int | None


@dataclass
class Ownership:
    year: int
    round: int
    original: str
    holder: str
    status: str  # own_no_trade | traded | inconsistent
    assumed_own: bool = False
    protection: str | None = None
    movement_ids: list[int] = field(default_factory=list)
    note: str | None = None


def _key(m: Move) -> tuple[date, int]:
    return (m.day or date.min, m.movement_id)


def classify(m: Move) -> str:
    if m.swap:
        return "swap"
    if COMPOSITE.search(m.description):
        return "composite"
    if m.year is None or m.round is None or (m.quantity or 1) != 1:
        return "unresolved"
    if m.original is None and m.frm is None:
        return "unresolved"
    return "single"


def derive(moves: list[Move], teams: list[str]) -> dict[str, Any]:
    singles = [m for m in moves if classify(m) == "single"]
    out: list[Ownership] = []
    for year in YEARS:
        for rnd in (1, 2):
            for team in teams:
                chain = []
                assumed = False
                for m in sorted(singles, key=_key):
                    if m.year != year or m.round != rnd:
                        continue
                    if m.original == team:
                        chain.append(m)
                    elif m.original is None and m.frm == team:
                        chain.append(m)
                        assumed = True
                if not chain:
                    out.append(Ownership(year, rnd, team, team, "own_no_trade"))
                    continue
                holder, ok, note = team, True, None
                for m in chain:
                    if m.frm is not None and m.frm != holder:
                        ok = False
                        note = (f"movement {m.movement_id}: sent by {m.frm}, but the ledger "
                                f"had {holder} holding it")  # fmt: skip
                    holder = m.to
                last = chain[-1]
                out.append(
                    Ownership(
                        year, rnd, team, holder, "traded" if ok else "inconsistent", assumed,
                        last.protection, [m.movement_id for m in chain], note,
                    )
                )  # fmt: skip
    return {
        "ownership": out,
        "swaps": [m for m in moves if classify(m) == "swap"],
        "composite": [m for m in moves if classify(m) == "composite"],
        "unresolved": [m for m in moves if classify(m) == "unresolved"],
    }


MOVES_SQL = """
SELECT m.movement_id, m.transaction_date, m.draft_year, m.round, m.is_swap, m.quantity,
       o.abbreviation AS original, f.abbreviation AS frm, t.abbreviation AS to_team,
       m.description, m.protection
FROM assets.pick_movements m
JOIN ref.teams t ON t.franchise_id = m.to_franchise_id
     AND (upper_inf(t.valid_during) OR upper(t.valid_during) > current_date)
LEFT JOIN ref.teams o ON o.franchise_id = m.original_franchise_id
     AND (upper_inf(o.valid_during) OR upper(o.valid_during) > current_date)
LEFT JOIN ref.teams f ON f.franchise_id = m.from_franchise_id
     AND (upper_inf(f.valid_during) OR upper(f.valid_during) > current_date)
"""


def load_moves(session: Any) -> list[Move]:
    from sqlalchemy import text

    rows = session.execute(text(MOVES_SQL)).mappings()
    return [
        Move(
            int(r["movement_id"]), r["transaction_date"], r["draft_year"], r["round"],
            bool(r["is_swap"]), r["original"], r["frm"], str(r["to_team"]),
            str(r["description"]), r["protection"], r["quantity"],
        )
        for r in rows
    ]  # fmt: skip


def current_teams(session: Any) -> list[str]:
    from sqlalchemy import text

    rows = session.execute(
        text(
            "SELECT DISTINCT abbreviation FROM ref.teams"
            " WHERE upper_inf(valid_during) OR upper(valid_during) > current_date"
        )
    ).all()
    return sorted(str(r[0]) for r in rows)
