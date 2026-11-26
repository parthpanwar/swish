"""Market value curve (open-market signings) and contract surplus for 2026-27.
Writes research/reports/valuation_market.json."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from swish.db.engine import session_factory
from swish.models.valuation import basis as b
from swish.models.valuation import market as mk

RAPM_MODEL = 3


def main() -> None:
    with session_factory()() as s:
        rep = b.replacement_level(s, RAPM_MODEL, 2026)
        sg = mk.signings(s, RAPM_MODEL, rep.net)
        curve = mk.MarketCurve().fit(sg["par"].to_numpy(), sg["cap_share"].to_numpy())
        sp = mk.surplus(s, curve, RAPM_MODEL, rep.net, 2026)
    grid = np.array([-100, 0, 50, 100, 150, 200, 300, 400, 500, 700])
    cur = sp[sp.season_id == 2026].dropna(subset=["surplus"])
    cols = ["name", "par", "salary", "market_value", "surplus"]
    report = {
        "replacement_net": round(rep.net, 3),
        "signings": len(sg), "first_seasons": sorted(sg["first_season"].unique().tolist()),
        "by_signed_via": sg["signed_via"].value_counts().to_dict(),
        "cv": mk.cross_validated_mae(sg),
        "curve": {int(g): round(float(v), 4) for g, v in zip(grid, curve.share(grid), strict=True)},
        "surplus_2026": {
            "players": len(cur), "rated_share": round(float(sp["par"].notna().mean()), 3),
            "top": cur.nlargest(12, "surplus")[cols].round(0).to_dict(orient="records"),
            "bottom": cur.nsmallest(12, "surplus")[cols].round(0).to_dict(orient="records"),
        },
    }  # fmt: skip
    Path("research/reports/valuation_market.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1, default=str))


if __name__ == "__main__":
    main()
