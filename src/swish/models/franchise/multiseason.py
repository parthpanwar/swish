"""Multi-season franchise simulation, v1 (docs/05 §5.9).

Starting from today's rosters and contract ledger, each simulated season:
1. **Ages players:** net rating += Normal(mu(age), sd(age)), from an empirical age curve
   (year-to-year change of SWISH-RAPM by age, shrunk toward the overall mean in thin buckets).
2. **Expires contracts:** a player whose ledger contract has ended is re-signed with
   probability ``resign_p`` if he's above replacement, otherwise he leaves. A departed player's
   minutes go to a replacement-level player.
3. **Sets team strength** = calibration(minutes-weighted rating) as in
   ``team_strength.model``; minutes weights are held at last season's.
4. **Re-centres** each simulated season to league-average strength 0. Departed players leave
   every team, so without this the whole league would drift down, and the margin is
   relative by definition.
5. **Draws wins** ~ Binomial(82, Phi(strength / sigma)), versus an average opponent.

**Policies are labelled assumptions,** not forecasts: re-sign probability, replacement-level
signings, no trades, no draft beyond replacement rookies. Uncertainty widens with the horizon;
beyond three seasons outputs are flagged "highly speculative" (docs/05 §5.9).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import norm
from sqlalchemy import text
from sqlalchemy.orm import Session

from swish.models.team_strength import model as tm

AGE_BINS = np.arange(19, 41)
MIN_BUCKET = 40


@dataclass
class Roster:
    players: pd.DataFrame  # player_id, franchise_id, net, w, age, last_season (contract)
    teams: pd.DataFrame  # franchise_id, abbr
    replacement: float
    calib: tm.Calibration
    sigma: float
    age_mu: np.ndarray  # indexed by age - 19
    age_sd: np.ndarray
    start_season: int
    notes: list[str] = field(default_factory=list)


def _q(session: Session, sql: str, **p: object) -> pd.DataFrame:
    return pd.DataFrame([dict(r) for r in session.execute(text(sql), p).mappings()])


def age_curve(session: Session, rapm_model_id: int) -> tuple[np.ndarray, np.ndarray, int]:
    df = _q(
        session,
        "SELECT r.player_id, r.season_id, r.net::float AS net, s.age::float AS age"
        " FROM ml.player_ratings r JOIN stats.player_season_stats s"
        " ON s.player_id = r.player_id AND s.season_id = r.season_id"
        " AND s.franchise_id IS NULL AND s.season_type = 'regular'"
        " WHERE r.model_id = :m AND r.possessions > 500",
        m=rapm_model_id,
    )
    nxt = df[["player_id", "season_id", "net"]].assign(season_id=df.season_id - 1)
    m = df.merge(nxt, on=["player_id", "season_id"], suffixes=("", "_next"))
    m["d"] = m["net_next"] - m["net"]
    m["a"] = m["age"].round().clip(AGE_BINS[0], AGE_BINS[-1]).astype(int)
    g = m.groupby("a")["d"].agg(["mean", "std", "count"]).reindex(AGE_BINS)
    mu0, sd0 = float(m["d"].mean()), float(m["d"].std())
    k = g["count"].fillna(0).to_numpy()
    shrink = k / (k + MIN_BUCKET)
    mu = shrink * g["mean"].fillna(mu0).to_numpy() + (1 - shrink) * mu0
    sd = shrink * g["std"].fillna(sd0).to_numpy() + (1 - shrink) * sd0
    return mu, sd, len(m)


def build(session: Session, rapm_model_id: int, replacement: float, season: int) -> Roster:
    inp = tm.load(session, rapm_model_id)
    raws = []
    for s in sorted(inp.start.season_id.unique()):
        if s >= season or s - 1 not in set(inp.ratings.season_id):
            continue
        r = tm.raw_ratings(
            inp.start[inp.start.season_id == s][["player_id", "franchise_id"]], inp, s, replacement
        )
        raws.append(r.assign(season_id=s))
    hist = pd.concat(raws).merge(inp.mov, on=["season_id", "franchise_id"])
    cal = tm.calibrate(hist["raw"].to_numpy(), hist["mov"].to_numpy())
    players = _q(
        session,
        """
        WITH roster AS (
            SELECT player_id, franchise_id FROM assets.roster_snapshots
            WHERE roster_status = 'standard'
              AND as_of = (SELECT max(as_of) FROM assets.roster_snapshots)
        ), rating AS (
            SELECT DISTINCT ON (player_id) player_id, net::float AS net
            FROM ml.player_ratings WHERE model_id = :m ORDER BY player_id, season_id DESC
        ), mins AS (
            SELECT DISTINCT ON (player_id) player_id, min::float AS w,
                   age::float + (:s - season_id) AS age
            FROM stats.player_season_stats WHERE franchise_id IS NULL AND season_type = 'regular'
              AND season_id < :s
            ORDER BY player_id, season_id DESC
        ), contract AS (
            SELECT pc.player_id, max(cy.season_id) AS last_season
            FROM finance.player_contracts pc JOIN finance.contract_years cy USING (contract_id)
            WHERE cy.season_id >= :s AND cy.option_type NOT IN ('player', 'early_termination')
            GROUP BY 1
        )
        SELECT r.player_id, r.franchise_id, rt.net, mn.w, mn.age, c.last_season
        FROM roster r LEFT JOIN rating rt USING (player_id) LEFT JOIN mins mn USING (player_id)
        LEFT JOIN contract c USING (player_id)
        """,
        m=rapm_model_id,
        s=season,
    )
    rookie_w = float(players["w"].median())
    players["net"] = players["net"].fillna(replacement)
    players["w"] = players["w"].fillna(rookie_w / 2)
    players["age"] = players["age"].fillna(21.0)
    # no ledger entry (or only a player option left): treat the contract as ending this season
    players["last_season"] = players["last_season"].fillna(season).astype(int)
    teams = _q(
        session,
        "SELECT DISTINCT franchise_id, abbreviation AS abbr FROM ref.teams"
        " WHERE upper_inf(valid_during) OR upper(valid_during) > current_date",
    )
    mu, sd, n = age_curve(session, rapm_model_id)
    games = _q(
        session,
        "SELECT home_pts - away_pts AS m FROM stats.games WHERE season_type = 'regular'"
        " AND was_played AND season_id BETWEEN :a AND :b",
        a=season - 3,
        b=season - 1,
    )
    sigma = float(games["m"].std())
    notes = [
        f"age curve from {n} consecutive player-seasons",
        f"calibration MOV = {cal.a:.2f} + {cal.b:.3f} x raw",
        "player options treated as declined (contract ends before the option year)",
    ]
    return Roster(players, teams, replacement, cal, sigma, mu, sd, season, notes)


def simulate(
    r: Roster, seasons: int = 10, iters: int = 10_000, resign_p: float = 0.6, seed: int = 0
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    p = r.players
    team_idx = {int(f): i for i, f in enumerate(r.teams.franchise_id)}
    tid = p["franchise_id"].map(team_idx).to_numpy()
    T = len(r.teams)
    w = p["w"].to_numpy()
    net = np.tile(p["net"].to_numpy(), (iters, 1))
    age = p["age"].to_numpy()
    last = p["last_season"].to_numpy()
    on = np.ones_like(net, dtype=bool)  # still on the team (else a replacement fills the minutes)
    wsum = np.bincount(tid, weights=w, minlength=T)
    out: list[dict[str, Any]] = []
    for y in range(1, seasons + 1):
        season = r.start_season + y
        a = np.clip(np.round(age + y).astype(int), AGE_BINS[0], AGE_BINS[-1]) - AGE_BINS[0]
        net = net + r.age_mu[a] + r.age_sd[a] * rng.standard_normal(net.shape)
        expiring = last == season - 1  # contract's final season just ended
        if expiring.any():
            keep = (rng.random((iters, int(expiring.sum()))) < resign_p) & (
                net[:, expiring] > r.replacement
            )
            on[:, expiring] &= keep
        eff = np.where(on, net, r.replacement)
        raw = np.zeros((iters, T))
        for t in range(T):
            m = tid == t
            raw[:, t] = 5 * (eff[:, m] @ w[m]) / wsum[t]
        strength = r.calib.a + r.calib.b * raw
        # league average margin is 0 by definition: other teams' departures are filled too
        strength -= strength.mean(axis=1, keepdims=True)
        wins = rng.binomial(82, norm.cdf(strength / r.sigma))
        for t in range(T):
            q = np.quantile(wins[:, t], [0.1, 0.5, 0.9])
            out.append({
                "abbr": str(r.teams.abbr[t]), "season_id": season, "horizon": y,
                "wins_p10": float(q[0]), "wins_p50": float(q[1]), "wins_p90": float(q[2]),
                "p_winning_record": round(float((wins[:, t] >= 42).mean()), 3),
                "strength_mean": round(float(strength[:, t].mean()), 2),
                "roster_retained": round(float(on[:, tid == t].mean()), 3),
                "speculative": y > 3,
            })  # fmt: skip
    return {"iterations": iters, "seasons": seasons, "resign_p": resign_p, "notes": r.notes,
            "rows": out}  # fmt: skip
