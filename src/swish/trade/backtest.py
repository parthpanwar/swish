"""Historical trade backtest (docs/05 §5.11), players only.

For every two-team trade in the NBA.com movement feed with players moving both ways:
- **Season of the trade** ``s``: July onward belongs to that year's season.
- **Predicted value of a player:** (SWISH-RAPM net in the latest window ending <= s-1 minus
  replacement) x mean possessions over his last three rated seasons <= s-1. That's expected PAR,
  using only information available before season s (look-ahead guard: every rating and
  possession figure has season_id <= s-1, asserted).
- **Realised value:** the player's PAR in seasons s+1 and s+2, wherever he played. A season with
  no rating counts 0.
- **Side value** = sum over players received minus sum over players sent. The sides of a
  two-team trade are mirror images, so each trade is scored once (side A = lower franchise id).

**Baselines:**
- (a) "got the best player": the side that receives the higher-scoring player (by points per
  game in s-1) wins;
- (b) change in total points per game (s-1) received.

Picks, cash and salary relief aren't in the feed's detail, so this tests **player valuation
only**, not whole trades.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sqlalchemy import text
from sqlalchemy.orm import Session

TRADES_SQL = """
SELECT t.transaction_id, t.transaction_date, a.player_id, a.to_franchise_id AS to_f
FROM assets.transactions t JOIN assets.transaction_assets a USING (transaction_id)
WHERE t.transaction_type = 'trade' AND a.asset_type = 'player' AND a.player_id IS NOT NULL
  AND a.to_franchise_id IS NOT NULL AND t.transaction_date BETWEEN :a AND :b
"""

RATINGS_SQL = """
SELECT player_id, season_id, net::float AS net, possessions::float AS poss
FROM ml.player_ratings WHERE model_id = :m
"""

PPG_SQL = """
SELECT player_id, season_id, pts::float / nullif(gp, 0) AS ppg FROM stats.player_season_stats
WHERE franchise_id IS NULL AND season_type = 'regular'
"""


def _season_of(d: pd.Series) -> pd.Series:
    out: pd.Series = np.where(d.dt.month >= 7, d.dt.year, d.dt.year - 1)
    return pd.Series(out, index=d.index)


def load(session: Session, rapm_model_id: int, first: str, last: str) -> dict[str, pd.DataFrame]:
    def q(sql: str, **p: object) -> pd.DataFrame:
        return pd.DataFrame([dict(r) for r in session.execute(text(sql), p).mappings()])

    tr = q(TRADES_SQL, a=first, b=last)
    tr["transaction_date"] = pd.to_datetime(tr["transaction_date"])
    tr["season"] = _season_of(tr["transaction_date"])
    return {"trades": tr, "ratings": q(RATINGS_SQL, m=rapm_model_id), "ppg": q(PPG_SQL)}


def predicted_par(r: pd.DataFrame, player: int, season: int, repl: float) -> float:
    h = r[(r.player_id == player) & (r.season_id <= season - 1)].sort_values("season_id")
    if h.empty:
        return 0.0  # no NBA impact record: a replacement-level asset
    assert int(h.season_id.max()) <= season - 1  # look-ahead guard
    last3 = h.tail(3)
    return float((h["net"].iloc[-1] - repl) * last3["poss"].mean() / 100.0)


def realised_par(r: pd.DataFrame, player: int, season: int, repl: float) -> float:
    h = r[(r.player_id == player) & r.season_id.between(season + 1, season + 2)]
    return float(((h["net"] - repl) * h["poss"] / 100.0).sum())


def run(data: dict[str, pd.DataFrame], repl: float) -> dict[str, Any]:
    tr, r, ppg = data["trades"], data["ratings"], data["ppg"]
    ppg_i = ppg.set_index(["player_id", "season_id"])["ppg"]
    rows = []
    for tid, g in tr.groupby("transaction_id"):
        teams = sorted(g["to_f"].unique())
        if len(teams) != 2 or g.groupby("to_f").size().min() < 1:
            continue
        s = int(g["season"].iloc[0])
        a = teams[0]
        pred = real = 0.0
        ppg_d = 0.0
        best_ppg = {True: -1.0, False: -1.0}
        for p, to_f in zip(g["player_id"], g["to_f"], strict=True):
            sign = 1.0 if to_f == a else -1.0
            pred += sign * predicted_par(r, int(p), s, repl)
            real += sign * realised_par(r, int(p), s, repl)
            v = ppg_i.get((int(p), s - 1))
            v = 0.0 if v is None or pd.isna(v) else float(v)
            ppg_d += sign * v
            best_ppg[to_f == a] = max(best_ppg[to_f == a], v)
        rows.append(
            {
                "transaction_id": int(str(tid)),
                "season": s,
                "players": len(g),
                "pred": pred,
                "real": real,
                "ppg_delta": ppg_d,
                "best_player_side": 1.0 if best_ppg[True] > best_ppg[False] else -1.0,
            }
        )
    df = pd.DataFrame(rows)
    clear = df[
        df["real"].abs() >= 50
    ]  # realised difference clearly non-zero (50 PAR ~ a rotation season)

    def hit(col: pd.Series, d: pd.DataFrame) -> float:
        return round(float((np.sign(col) == np.sign(d["real"])).mean()), 3)

    def rho(x: pd.Series, y: pd.Series) -> float:
        return round(float(spearmanr(x, y).statistic), 3)

    return {
        "trades": len(df),
        "clear_trades": len(clear),
        "spearman_model": rho(df["pred"], df["real"]),
        "spearman_ppg_delta": rho(df["ppg_delta"], df["real"]),
        "hit_rate_model_clear": hit(clear["pred"], clear),
        "hit_rate_best_player_clear": hit(clear["best_player_side"], clear),
        "hit_rate_ppg_delta_clear": hit(clear["ppg_delta"], clear),
        "calibration_bins": _bins(df),
        "frame": df,
    }


def _bins(df: pd.DataFrame) -> list[dict[str, float]]:
    """Mirror each trade (so bins are symmetric), then mean realised by predicted quintile."""
    m = pd.concat([df[["pred", "real"]], -df[["pred", "real"]]])
    m["bin"] = pd.qcut(m["pred"], 5, labels=False, duplicates="drop")
    out = []
    for _, g in m.groupby("bin"):
        out.append(
            {
                "pred_mean": round(float(g["pred"].mean()), 1),
                "real_mean": round(float(g["real"].mean()), 1),
                "n": len(g),
            }
        )
    return out


def run_expected(
    data: dict[str, pd.DataFrame], ex_frame: pd.DataFrame, repl: float
) -> dict[str, Any]:
    """Same backtest, predicted value = expected-PAR model, refitted for each trade season on
    player-seasons whose two-season outcome was known before the trade (season <= s-3)."""
    from swish.models.valuation.expected import ExpectedPar

    feats = {
        (int(p), int(se)): (float(r), float(a))
        for p, se, r, a in zip(
            ex_frame.player_id, ex_frame.season_id, ex_frame.raw, ex_frame.age, strict=True
        )
    }
    models: dict[int, ExpectedPar] = {}
    tr = data["trades"]
    for s in sorted(tr["season"].unique()):
        models[int(s)] = ExpectedPar.fit(ex_frame[ex_frame.season_id <= int(s) - 3])

    def pred(p: int, s: int) -> float:
        f = feats.get((p, s - 1))
        return 0.0 if f is None else models[s].predict_one(f[0], f[1])

    base = run(data, repl)["frame"]
    rows = []
    for tid, g in tr.groupby("transaction_id"):
        teams = sorted(g["to_f"].unique())
        if len(teams) != 2:
            continue
        s = int(g["season"].iloc[0])
        a = teams[0]
        rows.append(
            {
                "transaction_id": int(str(tid)),
                "pred_x": sum(
                    (1.0 if to_f == a else -1.0) * pred(int(p), s)
                    for p, to_f in zip(g["player_id"], g["to_f"], strict=True)
                ),
            }
        )
    df = base.merge(pd.DataFrame(rows), on="transaction_id")
    clear = df[df["real"].abs() >= 50]
    hit = round(float((np.sign(clear["pred_x"]) == np.sign(clear["real"])).mean()), 3)
    slope = float((df["pred_x"] * df["real"]).sum() / (df["pred_x"] ** 2).sum())
    slope_raw = float((df["pred"] * df["real"]).sum() / (df["pred"] ** 2).sum())
    return {
        "trades": len(df),
        "spearman_expected": round(float(spearmanr(df["pred_x"], df["real"]).statistic), 3),
        "hit_rate_expected_clear": hit,
        "calibration_slope_expected": round(slope, 3),
        "calibration_slope_raw": round(slope_raw, 3),
    }
