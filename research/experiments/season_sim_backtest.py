"""Coverage backtest of the season simulation from opening night, 2015-16..2025-26.

For each past season: rosters at the start, calibration on earlier seasons, every game
simulated. Checks: share of teams whose actual wins fall inside the simulated 80% band (target
about 0.80), and the Brier score of P(playoffs) vs a baseline (made the playoffs last season ->
the base rate among such teams). The 2019-20 and 2020-21 seasons were shortened, so only games
actually scheduled are simulated. Writes research/reports/season_sim_backtest.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sqlalchemy import text

from swish.db.engine import session_factory
from swish.models.team_strength import model as tm
from swish.models.team_strength import season as ss
from swish.models.valuation import basis as b

RAPM_MODEL = 3
ITERS = 1000


def main() -> None:
    out = []
    with session_factory()() as s:
        rep = b.replacement_level(s, RAPM_MODEL, 2026)
        inp = tm.load(s, RAPM_MODEL)
        actual = {
            (int(r[0]), int(r[1])): int(r[2])
            for r in s.execute(text(
                "SELECT season_id, f, sum(w) FROM ("
                " SELECT season_id, home_franchise_id f, (home_pts > away_pts)::int w"
                " FROM stats.games"
                "  WHERE season_type='regular' AND was_played UNION ALL"
                " SELECT season_id, away_franchise_id, (away_pts > home_pts)::int FROM stats.games"
                "  WHERE season_type='regular' AND was_played) x GROUP BY 1, 2"
            )).all() if r[1] is not None
        }  # fmt: skip
        po = {
            (int(r[0]), int(r[1]))
            for r in s.execute(text(
                "SELECT DISTINCT season_id, home_franchise_id FROM stats.games"
                " WHERE season_type='playoffs'"
            )).all()
        }  # fmt: skip
        for season in range(2015, 2026):
            lg = ss.build_league(s, season, RAPM_MODEL, rep.net, preseason=True, inp=inp)
            res = ss.simulate(lg, ITERS, seed=season)
            for t in res["teams"]:
                key = (season, t["franchise_id"])
                out.append({
                    "season": season, "abbr": t["abbr"], "wins": actual.get(key),
                    "p10": t["wins_p10"], "p90": t["wins_p90"], "mean": t["wins_mean"],
                    "p_playoffs": t["p_playoffs"], "made": key in po,
                    "made_prev": (season - 1, t["franchise_id"]) in po,
                })  # fmt: skip
    ok = [r for r in out if r["wins"] is not None]
    inside = np.mean([r["p10"] <= r["wins"] <= r["p90"] for r in ok])
    y = np.array([r["made"] for r in ok], float)
    p = np.array([r["p_playoffs"] for r in ok])
    prev = np.array([r["made_prev"] for r in ok])
    base = np.where(prev, y[prev].mean(), y[~prev].mean())
    by_season = {}
    for season in sorted({r["season"] for r in ok}):
        rs = [r for r in ok if r["season"] == season]
        by_season[season] = round(
            float(np.mean([r["p10"] <= r["wins"] <= r["p90"] for r in rs])), 3
        )
    report = {
        "team_seasons": len(ok),
        "coverage_80": round(float(inside), 3),
        "coverage_by_season": by_season,
        "wins_mae": round(float(np.mean([abs(r["mean"] - r["wins"]) for r in ok])), 2),
        "brier_playoffs": round(float(np.mean((p - y) ** 2)), 4),
        "brier_baseline_last_season": round(float(np.mean((base - y) ** 2)), 4),
        "note": "baseline rates use all seasons (in-sample), which favours the baseline",
    }
    Path("research/reports/season_sim_backtest.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
