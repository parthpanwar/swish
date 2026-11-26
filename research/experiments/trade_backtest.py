"""Historical trade backtest, players only. Writes research/reports/trade_backtest.json."""

from __future__ import annotations

import json
from pathlib import Path

from swish.db.engine import session_factory
from swish.models.valuation import basis as b
from swish.models.valuation import expected as ex
from swish.trade import backtest as bt

RAPM_MODEL = 3


def main() -> None:
    with session_factory()() as s:
        rep = b.replacement_level(s, RAPM_MODEL, 2026)
        data = bt.load(s, RAPM_MODEL, "2015-07-01", "2023-06-30")
    res = bt.run(data, rep.net)
    df = res.pop("frame")
    res["by_size"] = {
        "two_players": bt.run({**data, "trades": data["trades"][data["trades"].transaction_id.isin(
            df[df.players == 2].transaction_id)]}, rep.net)["spearman_model"],
    }  # fmt: skip
    with session_factory()() as s:
        fr = ex.frame(s, RAPM_MODEL, rep.net)
    res["expected_par_model"] = bt.run_expected(data, fr, rep.net)
    Path("research/reports/trade_backtest.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
