"""Backtest preseason team ratings vs a regressed-last-season baseline.
Writes research/reports/team_strength_eval.json."""

from __future__ import annotations

import json
from pathlib import Path

from swish.db.engine import session_factory
from swish.models.team_strength import model as tm
from swish.models.valuation import basis as b

RAPM_MODEL = 3


def main() -> None:
    with session_factory()() as s:
        rep = b.replacement_level(s, RAPM_MODEL, 2026)
        inp = tm.load(s, RAPM_MODEL)
    res = tm.backtest(inp, rep.net, 2015, 2025)
    res.pop("frame")
    Path("research/reports/team_strength_eval.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
