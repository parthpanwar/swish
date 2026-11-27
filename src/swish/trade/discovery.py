"""Trade discovery (docs/05 §5.10): players who fill a team's measured weaknesses.

1. **Archetype mix:** a team's minutes-weighted archetype mix = sum over its current roster of
   (2025-26 regular-season minutes x the player's latest soft archetype memberships), as
   shares.
2. **Contender profile:** the average mix of the teams with the highest simulated strength
   (latest season simulation).
3. **Gaps:** archetypes where the team's share is below the contender profile, largest first.
4. **Candidates:** players on other teams whose membership in a gap archetype is at least 0.5,
   with positive contract surplus (latest model), sorted by surplus. Each candidate carries
   his 2026-27 salary so salary matching can be checked in the trade desk.

**Description, not prescription:** a profile gap isn't proof of need, and contenders differ
from each other. It's a lead list for the trade desk.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

ARCH_MODEL = 1
MIN_MEMBERSHIP = 0.5
TOP_TEAMS = 8

MIX_SQL = """
WITH roster AS (
    SELECT r.player_id, t.abbreviation AS team FROM assets.roster_snapshots r
    JOIN ref.teams t ON t.franchise_id = r.franchise_id
         AND (upper_inf(t.valid_during) OR upper(t.valid_during) > current_date)
    WHERE r.roster_status = 'standard'
      AND r.as_of = (SELECT max(as_of) FROM assets.roster_snapshots)
), latest AS (
    SELECT player_id, max(season_id) AS season_id FROM ml.player_archetypes
    WHERE model_id = :m GROUP BY player_id
), mins AS (
    SELECT player_id, min::float AS minutes FROM stats.player_season_stats
    WHERE franchise_id IS NULL AND season_type = 'regular' AND season_id = :prev
)
SELECT ro.team, ro.player_id, p.full_name AS player, pa.archetype_id,
       pa.membership_prob::float AS membership, coalesce(mi.minutes, 0) AS minutes
FROM roster ro
JOIN ref.players p USING (player_id)
JOIN latest l USING (player_id)
JOIN ml.player_archetypes pa ON pa.player_id = ro.player_id AND pa.season_id = l.season_id
     AND pa.model_id = :m
LEFT JOIN mins mi ON mi.player_id = ro.player_id
"""


def _labels(session: Session) -> dict[int, str]:
    rows = session.execute(
        text("SELECT archetype_id, label FROM ml.archetype_definitions WHERE model_id = :m"),
        {"m": ARCH_MODEL},
    ).all()
    return {int(a): str(lab) for a, lab in rows}


def targets(session: Session, team: str, season: int, limit: int = 15) -> dict[str, Any]:
    df = pd.DataFrame(
        [
            dict(r)
            for r in session.execute(
                text(MIX_SQL), {"m": ARCH_MODEL, "prev": season - 1}
            ).mappings()
        ]
    )
    df["w"] = df["minutes"] * df["membership"]
    mix = df.pivot_table(index="team", columns="archetype_id", values="w", aggfunc="sum").fillna(0)
    mix = mix.div(mix.sum(axis=1), axis=0)
    strength: dict[str, float] = dict(
        session.execute(
            text(
                "SELECT t.abbreviation, o.strength_mean::float FROM sim.team_outcomes o"
                " JOIN ref.teams t ON t.franchise_id = o.franchise_id"
                " AND (upper_inf(t.valid_during) OR upper(t.valid_during) > current_date)"
                " WHERE o.run_id = (SELECT max(run_id) FROM sim.season_runs)"
            )
        ).all()
    )
    top = sorted(strength, key=lambda t: -strength[t])[:TOP_TEAMS]
    profile = mix.loc[[t for t in top if t in mix.index]].mean()
    if team not in mix.index:
        raise LookupError(f"no archetype mix for {team}")
    gap = (profile - mix.loc[team]).sort_values(ascending=False)
    gaps = [int(str(a)) for a, g in zip(gap.index, gap.to_numpy(), strict=True) if g > 0]
    labels = _labels(session)

    surplus: dict[int, int] = dict(
        session.execute(
            text(
                "SELECT player_id, surplus_usd FROM ml.contract_surplus"
                " WHERE model_id = (SELECT max(model_id) FROM ml.models"
                "  WHERE name = 'contract_surplus') AND season_id = :s"
            ),
            {"s": season},
        ).all()
    )
    salary: dict[int, int] = dict(
        session.execute(
            text(
                "SELECT player_id, salary_usd FROM ml.contract_surplus"
                " WHERE model_id = (SELECT max(model_id) FROM ml.models"
                "  WHERE name = 'contract_surplus') AND season_id = :s"
            ),
            {"s": season},
        ).all()
    )
    cand = df[
        (df.team != team) & df.archetype_id.isin(gaps[:3]) & (df.membership >= MIN_MEMBERSHIP)
    ].copy()
    cand["surplus"] = cand["player_id"].map(surplus)
    cand = cand[cand["surplus"].notna() & (cand["surplus"] > 0)]
    cand = cand.sort_values("surplus", ascending=False).head(limit)
    recs: list[dict[str, Any]] = cand.to_dict("records")  # type: ignore[assignment]
    team_mix = {int(str(k)): float(str(v)) for k, v in mix.loc[team].to_dict().items()}
    prof = {int(str(k)): float(str(v)) for k, v in profile.to_dict().items()}
    gap_d = {int(str(k)): float(str(v)) for k, v in gap.to_dict().items()}
    return {
        "kind": "predicted",
        "team": team,
        "contenders": top,
        "gaps": [
            {
                "archetype_id": a,
                "label": labels.get(a, str(a)),
                "team_share": round(team_mix.get(a, 0.0), 3),
                "contender_share": round(prof.get(a, 0.0), 3),
                "gap": round(gap_d[a], 3),
            }
            for a in gaps[:3]
        ],
        "candidates": [
            {
                "player_id": int(r["player_id"]),
                "player": str(r["player"]),
                "team": str(r["team"]),
                "archetype": labels.get(int(r["archetype_id"]), str(r["archetype_id"])),
                "membership": round(float(r["membership"]), 2),
                "surplus_2026": int(r["surplus"]),
                "salary_2026": int(salary.get(int(r["player_id"]), 0)),
            }
            for r in recs
        ],
        "note": "profile gaps vs the simulation's strongest teams; leads, not recommendations",
        "n_rated_players": int(df["player_id"].nunique()),
        "mix_total_check": float(np.round(mix.sum(axis=1).mean(), 3)),
    }
