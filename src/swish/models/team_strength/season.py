"""Season Monte Carlo (docs/05 §5.8) with the 2027 "3-2-1" draft lottery.

1. **Team strength:** a preseason rating from current rosters (``model.raw_ratings`` and a
   calibration fitted on earlier seasons), with prior SD = the calibration's residual SD. It's
   updated with the margins observed so far this season, a normal-normal update where each game
   has noise ``sigma``.
2. **Games:** home margin ~ Normal(hca + s_home - s_away, sigma). ``hca`` and ``sigma`` are
   fitted on recent seasons.
3. **Per iteration:** team strengths are drawn from their posteriors, the remaining schedule is
   played, then conference standings are set (ties at random), then the play-in and best-of-seven
   playoffs (2-2-1-1-1 home court to the better record), then the lottery.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from scipy.stats import norm
from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.models.team_strength import model as tm

LOTTERY_PATH = (
    Path(__file__).resolve().parents[4] / "data" / "curated" / "draft" / "lottery_2027.yaml"
)
HOME_PATTERN = np.array([1, 1, 0, 0, 1, 0, 1], dtype=bool)  # higher seed at home


@dataclass
class League:
    teams: pd.DataFrame  # franchise_id, abbr, conference, mean, sd
    played: pd.DataFrame  # home, away, margin
    remaining: pd.DataFrame  # home, away, neutral
    hca: float
    sigma: float
    notes: list[str] = field(default_factory=list)


def _q(session: Session, sql: str, **p: object) -> pd.DataFrame:
    return pd.DataFrame([dict(r) for r in session.execute(text(sql), p).mappings()])


def build_league(
    session: Session,
    season: int,
    rapm_model_id: int,
    replacement_net: float,
    preseason: bool = False,
    inp: tm.Inputs | None = None,
    moves: dict[int, int] | None = None,
) -> League:
    """``preseason=True`` rebuilds a past season from opening night: season-start rosters,
    no games played, every regular-season game still to play (for backtests)."""
    inp = inp or tm.load(session, rapm_model_id)
    # calibration on all completed seasons before `season`
    raws = []
    for s in sorted(inp.start.season_id.unique()):
        if s >= season or s - 1 not in set(inp.ratings.season_id):
            continue
        r = tm.raw_ratings(
            inp.start[inp.start.season_id == s][["player_id", "franchise_id"]],
            inp,
            s,
            replacement_net,
        )
        raws.append(r.assign(season_id=s))
    hist = pd.concat(raws).merge(inp.mov, on=["season_id", "franchise_id"])
    cal = tm.calibrate(hist["raw"].to_numpy(), hist["mov"].to_numpy())

    if preseason:
        roster = inp.start[inp.start.season_id == season][["player_id", "franchise_id"]]
    else:
        roster = _q(
            session,
            "SELECT player_id, franchise_id FROM assets.roster_snapshots"
            " WHERE roster_status = 'standard'"
            " AND as_of = (SELECT max(as_of) FROM assets.roster_snapshots)",
        )
    pre = tm.raw_ratings(roster, inp, season, replacement_net)
    pre["pre"] = cal.a + cal.b * pre["raw"]
    teams = _q(
        session,
        "SELECT ts.franchise_id, t.abbreviation AS abbr, ts.conference FROM ref.team_seasons ts"
        " JOIN ref.teams t ON t.franchise_id = ts.franchise_id"
        " AND (upper_inf(t.valid_during) OR upper(t.valid_during) > current_date)"
        " WHERE ts.season_id = :s",
        s=season,
    ).merge(pre[["franchise_id", "pre"]], on="franchise_id")

    games = _q(
        session,
        "SELECT home_franchise_id AS home, away_franchise_id AS away,"
        " home_pts - away_pts AS margin, was_played, is_neutral_site AS neutral, season_id"
        " FROM stats.games WHERE season_type = 'regular' AND season_id BETWEEN :a AND :s"
        " AND home_franchise_id IS NOT NULL AND away_franchise_id IS NOT NULL",
        a=season - 3,
        s=season,
    )
    hist_g = games[(games.season_id < season) & games.was_played]
    hca = float(hist_g["margin"].mean())
    mov = inp.mov[inp.mov.season_id.between(season - 3, season - 1)].set_index(
        ["season_id", "franchise_id"]
    )["mov"]
    exp = (
        hca
        + mov.reindex(list(zip(hist_g.season_id, hist_g.home, strict=True))).to_numpy()
        - mov.reindex(list(zip(hist_g.season_id, hist_g.away, strict=True))).to_numpy()
    )
    sigma = float(np.nanstd(hist_g["margin"].to_numpy() - exp))

    cur = games[games.season_id == season]
    if preseason:
        played = cur.iloc[0:0][["home", "away", "margin"]]
        remaining = cur[["home", "away", "neutral"]]
    else:
        played = cur[cur.was_played][["home", "away", "margin"]]
        remaining = cur[~cur.was_played][["home", "away", "neutral"]]
    # normal-normal update of strength with this season's margins (home edge removed)
    adj = pd.concat([
        pd.DataFrame({"f": played.home, "m": played.margin - hca}),
        pd.DataFrame({"f": played.away, "m": -(played.margin - hca)}),
    ])  # fmt: skip
    obs = adj.groupby("f")["m"].agg(["sum", "count"])
    tau2, s2 = cal.resid_sd**2, sigma**2
    n = teams["franchise_id"].map(obs["count"]).fillna(0).to_numpy()
    tot = teams["franchise_id"].map(obs["sum"]).fillna(0).to_numpy()
    prec = 1 / tau2 + n / s2
    teams["mean"] = (teams["pre"] / tau2 + tot / s2) / prec
    teams["sd"] = np.sqrt(1 / prec)
    if moves:
        # a trade changes the roster from now on: shift each team's strength by the change in
        # its calibrated roster rating (games already played keep their results)
        moved = roster.copy()
        moved["franchise_id"] = [moves.get(int(p), int(f)) for p, f in
                                 zip(moved.player_id, moved.franchise_id, strict=True)]  # fmt: skip
        after = tm.raw_ratings(moved, inp, season, replacement_net).set_index("franchise_id")
        before = pre.set_index("franchise_id")["raw"]
        delta = cal.b * (after["raw"] - before).fillna(0.0)
        teams["mean"] = teams["mean"] + teams["franchise_id"].map(delta).fillna(0.0).to_numpy()
    teams["games_played"] = n
    notes = [
        f"calibration MOV = {cal.a:.2f} + {cal.b:.3f} x raw (resid SD {cal.resid_sd:.2f})",
        f"home court {hca:.2f} pts, game sigma {sigma:.2f}",
        f"{len(played)} games played, {len(remaining)} scheduled games left",
    ]
    return League(teams.reset_index(drop=True), played, remaining, hca, sigma, notes)


def _p_home(
    diff: np.ndarray, hca: float, sigma: float, neutral: np.ndarray | bool = False
) -> np.ndarray:
    out: np.ndarray = norm.cdf((np.where(neutral, 0.0, hca) + diff) / sigma)
    return out


@dataclass
class LotteryRules:
    balls_non_play_in: int
    balls_relegated: int
    balls_9_10: int
    balls_7v8_loser: int
    relegated_floor: int
    no_first: set[str]
    no_top5: set[str]


def load_lottery(path: Path = LOTTERY_PATH) -> LotteryRules:
    d: dict[str, Any] = yaml.safe_load(path.read_text())
    b, r = d["balls"], d["restrictions"]
    return LotteryRules(
        b["non_play_in"],
        b["relegated"],
        b["play_in_9_10"],
        b["play_in_7v8_loser"],
        d["floors"]["relegated_worst_pick"],
        set(r["no_first_pick_2027"]),
        set(r["no_top_five_2027"]),
    )


def draw_lottery(
    teams: list[int],
    balls: np.ndarray,
    relegated: set[int],
    banned: dict[int, int],
    floor: int,
    rng: np.random.Generator,
) -> list[int]:
    """Order of picks 1..len(teams). ``banned[t] = k`` means team t can't take picks 1..k."""
    left = list(range(len(teams)))
    order: list[int] = []
    for pick in range(1, len(teams) + 1):
        rel_left = [i for i in left if teams[i] in relegated]
        pool = rel_left if pick <= floor and len(rel_left) >= floor - pick + 1 else left
        pool = [i for i in pool if banned.get(teams[i], 0) < pick] or pool
        w = balls[pool].astype(float)
        i = pool[int(rng.choice(len(pool), p=w / w.sum()))]
        order.append(teams[i])
        left.remove(i)
    return order


def _series(
    a: np.ndarray, b: np.ndarray, hca: float, sigma: float, rng: np.random.Generator
) -> np.ndarray:
    """a has home court. Returns True where a wins a best-of-seven."""
    diff = a - b
    p = np.where(
        HOME_PATTERN[None, :],
        _p_home(diff[:, None], hca, sigma),
        1 - _p_home(-diff[:, None], hca, sigma),
    )
    wins = (rng.random(p.shape) < p).cumsum(axis=1)
    losses = np.arange(1, 8)[None, :] - wins
    # first game index where a reaches 4 vs b reaches 4
    a4 = np.where((wins >= 4).any(axis=1), (wins >= 4).argmax(axis=1), 99)
    b4 = np.where((losses >= 4).any(axis=1), (losses >= 4).argmax(axis=1), 99)
    out: np.ndarray = a4 < b4
    return out


def simulate(
    lg: League, iters: int, seed: int = 0, lottery: LotteryRules | None = None
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    lot = lottery or load_lottery()
    T = len(lg.teams)
    idx = {int(f): i for i, f in enumerate(lg.teams.franchise_id)}
    abbr = lg.teams["abbr"].tolist()
    conf = lg.teams["conference"].to_numpy()
    strength = lg.teams["mean"].to_numpy()[None, :] + lg.teams["sd"].to_numpy()[
        None, :
    ] * rng.standard_normal((iters, T))

    wins = np.zeros((iters, T))
    pl = lg.played
    for h, a, mg in zip(pl.home, pl.away, pl.margin, strict=True):
        wins[:, idx[int(h)] if mg > 0 else idx[int(a)]] += 1
    rem = lg.remaining
    hi = np.array([idx[int(h)] for h in rem.home])
    ai = np.array([idx[int(a)] for a in rem.away])
    if len(hi):
        p = _p_home(
            strength[:, hi] - strength[:, ai], lg.hca, lg.sigma, rem["neutral"].to_numpy()[None, :]
        )
        hw = rng.random(p.shape) < p
        np.add.at(wins, (np.arange(iters)[:, None], hi[None, :].repeat(iters, 0)), hw)
        np.add.at(wins, (np.arange(iters)[:, None], ai[None, :].repeat(iters, 0)), ~hw)
    record = wins + rng.random((iters, T)) * 1e-3  # random tiebreak

    playoffs = np.zeros((iters, T), bool)
    title = np.zeros((iters, T), bool)
    finals = np.zeros((iters, T), bool)
    pick = np.zeros((iters, T), int)
    rel_floor = lot.relegated_floor
    banned = {i: 1 for i, t in enumerate(abbr) if t in lot.no_first}
    banned.update({i: 5 for i, t in enumerate(abbr) if t in lot.no_top5})
    for it in range(iters):
        champs: dict[str, int] = {}
        lottery_balls: dict[int, int] = {}
        for c in ("East", "West"):
            members = np.flatnonzero(conf == c)
            ranked = members[np.argsort(-record[it, members])]
            seeds = list(ranked[:6])
            s7, s8, s9, s10 = ranked[6:10]
            st = strength[it]
            g1 = s7 if rng.random() < _p_home(np.array(st[s7] - st[s8]), lg.hca, lg.sigma) else s8
            l1 = s8 if g1 == s7 else s7
            g2 = s9 if rng.random() < _p_home(np.array(st[s9] - st[s10]), lg.hca, lg.sigma) else s10
            g3 = l1 if rng.random() < _p_home(np.array(st[l1] - st[g2]), lg.hca, lg.sigma) else g2
            seeds += [g1, g3]
            playoffs[it, seeds] = True
            for t in ranked[10:]:
                lottery_balls[int(t)] = lot.balls_non_play_in
            lottery_balls[int(s9)] = lot.balls_9_10
            lottery_balls[int(s10)] = lot.balls_9_10
            lottery_balls[int(l1)] = lot.balls_7v8_loser
            # bracket 1v8, 4v5, 3v6, 2v7
            bracket = [
                seeds[0],
                seeds[7],
                seeds[3],
                seeds[4],
                seeds[2],
                seeds[5],
                seeds[1],
                seeds[6],
            ]
            while len(bracket) > 1:
                nxt = []
                for x, y in zip(bracket[0::2], bracket[1::2], strict=True):
                    hx = record[it, x] >= record[it, y]
                    hi_, lo_ = (x, y) if hx else (y, x)
                    w = _series(np.array([st[hi_]]), np.array([st[lo_]]), lg.hca, lg.sigma, rng)[0]
                    nxt.append(hi_ if w else lo_)
                bracket = nxt
            champs[c] = bracket[0]
        e, w_ = champs["East"], champs["West"]
        finals[it, [e, w_]] = True
        he = record[it, e] >= record[it, w_]
        hi_, lo_ = (e, w_) if he else (w_, e)
        win = _series(
            np.array([strength[it, hi_]]), np.array([strength[it, lo_]]), lg.hca, lg.sigma, rng
        )[0]
        title[it, hi_ if win else lo_] = True

        part = sorted(lottery_balls, key=lambda t: record[it, t])
        relegated = set(part[:3])
        balls = np.array(
            [lot.balls_relegated if t in relegated else lottery_balls[t] for t in part]
        )
        order = draw_lottery(part, balls, relegated, banned, rel_floor, rng)
        for k, t in enumerate(order, start=1):
            pick[it, t] = k
        rest = [t for t in np.argsort(record[it]) if t not in lottery_balls]
        for k, t in enumerate(rest, start=len(order) + 1):
            pick[it, t] = k

    out_teams = []
    for i, t in enumerate(abbr):
        dist = np.bincount(pick[:, i], minlength=31)[1:] / iters
        out_teams.append(
            {
                "abbr": t,
                "franchise_id": int(lg.teams.franchise_id[i]),
                "conference": str(conf[i]),
                "strength_mean": round(float(lg.teams["mean"][i]), 2),
                "strength_sd": round(float(lg.teams["sd"][i]), 2),
                "wins_mean": round(float(wins[:, i].mean()), 1),
                "wins_p10": float(np.quantile(wins[:, i], 0.1)),
                "wins_p90": float(np.quantile(wins[:, i], 0.9)),
                "p_playoffs": round(float(playoffs[:, i].mean()), 4),
                "p_finals": round(float(finals[:, i].mean()), 4),
                "p_title": round(float(title[:, i].mean()), 4),
                "pick_dist": [round(float(x), 4) for x in dist],
            }
        )
    return {"iterations": iters, "seed": seed, "notes": lg.notes, "teams": out_teams}
