"""Preseason team rating from player ratings, calibrated to team margin of victory.

For season s, each team's **raw rating** = 5 x the minutes-weighted mean SWISH-RAPM net
(window ending s-1) of the players it starts the season with. A player's weight is his
regular-season minutes in s-1. Players with no rated season s-1 (rookies, returners) get the
replacement net; their weight is the median minutes of first-year players in earlier seasons.
**Season-start team** = the team of a player's first game in s (known after opening night).

**Calibration:** MOV_s = a + b x raw_s, fitted on earlier seasons only. The baseline is last
season's MOV regressed one third to the mean (0).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

TEAM_MOV_SQL = """
SELECT season_id, franchise_id, avg(margin)::float AS mov, count(*) AS games FROM (
    SELECT season_id, home_franchise_id AS franchise_id, home_pts - away_pts AS margin
    FROM stats.games WHERE season_type = 'regular' AND was_played
    UNION ALL
    SELECT season_id, away_franchise_id, away_pts - home_pts
    FROM stats.games WHERE season_type = 'regular' AND was_played
) g GROUP BY 1, 2
"""

START_TEAM_SQL = """
SELECT DISTINCT ON (l.player_id, g.season_id) l.player_id, g.season_id, l.franchise_id
FROM stats.player_game_logs l JOIN stats.games g USING (game_id)
WHERE g.season_type = 'regular' AND g.was_played AND coalesce(l.min, 0) > 0
ORDER BY l.player_id, g.season_id, g.game_date
"""

MINUTES_SQL = """
SELECT player_id, season_id, min::float AS minutes, from_year
FROM stats.player_season_stats s JOIN ref.players p USING (player_id)
WHERE s.franchise_id IS NULL AND s.season_type = 'regular'
"""

RATINGS_SQL = """
SELECT player_id, season_id, net::float AS net FROM ml.player_ratings WHERE model_id = :m
"""


def _frame(session: Session, sql: str, **params: object) -> pd.DataFrame:
    return pd.DataFrame([dict(r) for r in session.execute(text(sql), params).mappings()])


@dataclass
class Inputs:
    mov: pd.DataFrame
    start: pd.DataFrame
    minutes: pd.DataFrame
    ratings: pd.DataFrame


def load(session: Session, rapm_model_id: int) -> Inputs:
    return Inputs(
        _frame(session, TEAM_MOV_SQL), _frame(session, START_TEAM_SQL),
        _frame(session, MINUTES_SQL), _frame(session, RATINGS_SQL, m=rapm_model_id),
    )  # fmt: skip


def raw_ratings(
    roster: pd.DataFrame, inp: Inputs, season: int, replacement_net: float
) -> pd.DataFrame:
    """``roster``: player_id, franchise_id for season ``season``. Returns franchise_id, raw."""
    prev = season - 1
    mins = inp.minutes[inp.minutes.season_id == prev].set_index("player_id")["minutes"]
    rate = inp.ratings[inp.ratings.season_id == prev].set_index("player_id")["net"]
    rookies = inp.minutes[
        (inp.minutes.season_id < season) & (inp.minutes.season_id == inp.minutes.from_year)
    ]
    rookie_min = float(rookies["minutes"].median()) if len(rookies) else 0.0
    r = roster.copy()
    r["net"] = r["player_id"].map(rate)
    r["w"] = r["player_id"].map(mins)
    unrated = r["net"].isna()
    r.loc[unrated, "net"] = replacement_net
    r.loc[unrated & r["w"].isna(), "w"] = rookie_min
    r["w"] = r["w"].fillna(rookie_min)
    r["nw"] = r["net"] * r["w"]
    g = r.groupby("franchise_id")[["nw", "w"]].sum()
    out = pd.DataFrame({"franchise_id": g.index, "raw": 5 * g["nw"] / g["w"]})
    return out.reset_index(drop=True)


@dataclass
class Calibration:
    a: float
    b: float
    resid_sd: float


def calibrate(raw: np.ndarray, mov: np.ndarray) -> Calibration:
    b, a = np.polyfit(raw, mov, 1)
    resid = mov - (a + b * raw)
    return Calibration(float(a), float(b), float(resid.std(ddof=2)))


def backtest(
    inp: Inputs, replacement_net: float, first_test: int, last_test: int
) -> dict[str, object]:
    rows = []
    for s in range(min(inp.ratings.season_id) + 1, last_test + 1):
        roster = inp.start[inp.start.season_id == s][["player_id", "franchise_id"]]
        if roster.empty:
            continue
        raw = raw_ratings(roster, inp, s, replacement_net)
        raw["season_id"] = s
        rows.append(raw)
    raws = pd.concat(rows)
    mov = inp.mov.copy()
    prev = mov.assign(season_id=mov.season_id + 1)[["season_id", "franchise_id", "mov"]].rename(
        columns={"mov": "mov_prev"}
    )
    df = raws.merge(mov, on=["season_id", "franchise_id"]).merge(
        prev, on=["season_id", "franchise_id"], how="left"
    )
    preds = []
    for s in range(first_test, last_test + 1):
        tr, te = df[df.season_id < s], df[df.season_id == s]
        if te.empty or len(tr) < 60:
            continue
        cal = calibrate(tr["raw"].to_numpy(), tr["mov"].to_numpy())
        te = te.assign(
            pred=cal.a + cal.b * te["raw"], base=te["mov_prev"].fillna(0.0) * 2 / 3, b=cal.b
        )
        preds.append(te)
    p = pd.concat(preds)

    def rmse(x: pd.Series) -> float:
        return round(float(np.sqrt(np.mean(np.square(x)))), 3)

    by: dict[int, dict[str, float]] = {}
    for season in sorted(p["season_id"].unique()):
        g = p[p.season_id == season]
        by[int(season)] = {
            "model": rmse(g["mov"] - g["pred"]),
            "baseline": rmse(g["mov"] - g["base"]),
        }
    return {
        "seasons": by,
        "rmse_model": rmse(p["mov"] - p["pred"]),
        "rmse_baseline": rmse(p["mov"] - p["base"]),
        "rmse_blend": rmse(p["mov"] - (p["pred"] + p["base"]) / 2),
        "seasons_model_better": int(sum(v["model"] < v["baseline"] for v in by.values())),
        "n_team_seasons": len(p),
        "frame": df,
    }
