"""Run the 2026-27 season Monte Carlo. Writes research/reports/season_sim_2026.json."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from swish.db.engine import session_factory
from swish.models.team_strength import season as ss
from swish.models.valuation import basis as b

RAPM_MODEL = 3


def main() -> None:
    iters = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    with session_factory()() as s:
        rep = b.replacement_level(s, RAPM_MODEL, 2026)
        lg = ss.build_league(s, 2026, RAPM_MODEL, rep.net)
    t0 = time.time()
    res = ss.simulate(lg, iters)
    res["seconds"] = round(time.time() - t0, 1)
    Path("research/reports/season_sim_2026.json").write_text(json.dumps(res, indent=1))
    print(res["notes"], res["seconds"], "s")
    for t in sorted(res["teams"], key=lambda t: -t["wins_mean"]):
        top4 = sum(t["pick_dist"][:4])
        print(
            f"{t['abbr']} {t['conference']} str {t['strength_mean']:+.1f}±{t['strength_sd']:.1f} "
            f"W {t['wins_mean']} PO {t['p_playoffs']:.2f} title {t['p_title']:.3f} "
            f"#1 {t['pick_dist'][0]:.3f} top4 {top4:.2f}"
        )


if __name__ == "__main__":
    main()
