"""Pick-ownership derivation on synthetic movements."""

from __future__ import annotations

from datetime import date

from swish.trade.picks import Move, classify, derive


def mv(i: int, day: str, year: int | None, rnd: int | None, frm: str | None, to: str,
       original: str | None = None, desc: str = "pick", swap: bool = False,
       qty: int | None = 1) -> Move:  # fmt: skip
    return Move(i, date.fromisoformat(day), year, rnd, swap, original, frm, to, desc, None, qty)


def test_chain_and_statuses() -> None:
    moves = [
        mv(1, "2024-07-06", 2029, 1, "NYK", "BKN"),  # assumed own NYK 2029 1st
        mv(2, "2025-02-01", 2029, 1, "BKN", "HOU", original="NYK"),  # explicit, consistent
        mv(3, "2025-02-01", 2030, 1, "MIN", "SAS", original="DAL"),  # chain doesn't start at DAL
        mv(4, "2025-02-01", 2031, 2, "PHX", "UTA", desc="2031 second-round pick swap", swap=True),
        mv(5, "2025-02-01", 2029, 1, "UTA", "PHX",
           desc="2029 least favorable first-round pick (via Cleveland, Minnesota*, or Utah)"),
        mv(6, "2025-02-01", None, 2, "OKC", "NYK", desc="Five future second-round picks", qty=5),
    ]  # fmt: skip
    r = derive(moves, ["NYK", "DAL", "BOS"])
    own = {(o.year, o.round, o.original): o for o in r["ownership"]}
    nyk = own[(2029, 1, "NYK")]
    assert nyk.holder == "HOU" and nyk.status == "traded" and nyk.assumed_own
    assert nyk.movement_ids == [1, 2]
    dal = own[(2030, 1, "DAL")]
    assert dal.status == "inconsistent" and dal.holder == "SAS"
    assert own[(2027, 1, "BOS")].status == "own_no_trade"
    assert [m.movement_id for m in r["swaps"]] == [4]
    assert [m.movement_id for m in r["composite"]] == [5]
    assert [m.movement_id for m in r["unresolved"]] == [6]
    assert classify(moves[0]) == "single"
