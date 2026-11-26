"""Replacement level and the draft-pick value-by-slot curve (valuation v1 basis).
Writes research/reports/valuation_basis.json."""

from __future__ import annotations

import json
from pathlib import Path

from swish.db.engine import session_factory
from swish.models.valuation import basis as b

RAPM_MODEL = 3
CONTRACT_SEASON = 2026
DRAFTS = (2012, 2021)  # first four seasons all rated (ratings 2012-13 .. 2025-26)


def main() -> None:
    with session_factory()() as s:
        rep = b.replacement_level(s, RAPM_MODEL, CONTRACT_SEASON)
        r = b.ratings(s, RAPM_MODEL)
        draft = b.drafted(s, *DRAFTS)
    out = b.pick_outcomes(draft, r, rep.net)
    curve = b.slot_curve(out)
    report = {
        "replacement": {"net": round(rep.net, 3), "se": round(rep.se, 3), "players": rep.players},
        "drafts": list(DRAFTS),
        "picks": len(out),
        "bands": b.band_quantiles(out),
        "curve": curve.round(2).to_dict(orient="records"),
        "top_outcomes": out.nlargest(10, "par4")[["name", "draft_year", "draft_number", "par4"]]
        .round(1)
        .to_dict(orient="records"),
    }
    Path("research/reports/valuation_basis.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({k: report[k] for k in ("replacement", "drafts", "picks", "bands")}, indent=1))
    print(curve.iloc[[0, 1, 2, 4, 9, 14, 19, 29, 39, 59]].round(1).to_string(index=False))
    print(report["top_outcomes"])


if __name__ == "__main__":
    main()
