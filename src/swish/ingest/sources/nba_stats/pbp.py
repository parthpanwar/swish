"""Play-by-play (``playbyplayv3``) and lineup stints built from it.

Who is on the floor:
- ``playbyplayv3`` substitution rows carry only the **outgoing** player's id; the incoming one is
  named in the description ("SUB: Jackson Jr. FOR Ryan"). We resolve that name against names the
  same game's actions use for that team's players, then against box-score participants.
- Period starters are inferred: a player whose first appearance in the period is anything other
  than being subbed in was on the floor at the start. If that does not give exactly five per
  team (a player who logs nothing all period, or a bench technical), we use NBA Stats
  ``gamerotation`` for that game instead (``lineup_source = 'rotation'``).

Stint counts (FGA, FTA, OREB, TOV) feed an Oliver possession **estimate**; points come from the
score changes in the feed, so stint points always sum to the feed's final score.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from nba_api.stats.endpoints import gamerotation, playbyplayv3

from swish.ingest.errors import SchemaDriftError
from swish.ingest.sources.nba_stats.resultsets import parse_result_sets, require_columns
from swish.ingest.sources.nba_stats.transport import endpoint_request
from swish.ingest.transport import RequestSpec

QUARTER_SEC = 720
ROTATION_TOLERANCE_SEC = 3.0  # gamerotation in/out times can sit a few seconds off the feed
OVERTIME_SEC = 300
_CLOCK = re.compile(r"^PT(\d+)M(\d+(?:\.\d+)?)S$")
_SUB = re.compile(r"^SUB:\s*(?P<incoming>.+?)\s+FOR\s+(?P<outgoing>.+?)\s*$")
_FT_OF = re.compile(r"(\d+)\s+of\s+(\d+)", re.IGNORECASE)


class StintError(Exception):
    """Lineups could not be reconstructed consistently from this method."""


# ---------------------------------------------------------------- requests


def pbp_request(game_id: str, *, finalized: bool) -> RequestSpec:
    ep, params = endpoint_request(playbyplayv3.PlayByPlayV3, game_id=game_id)
    return RequestSpec(ep, params, partition=game_id[3:5], reuse_cache=finalized)


def rotation_request(game_id: str, *, finalized: bool) -> RequestSpec:
    ep, params = endpoint_request(gamerotation.GameRotation, game_id=game_id)
    return RequestSpec(ep, params, partition=game_id[3:5], reuse_cache=finalized)


# ---------------------------------------------------------------- parsing


def parse_clock(clock: str) -> float:
    m = _CLOCK.match(clock or "")
    if not m:
        raise SchemaDriftError(f"unrecognised clock {clock!r}")
    return int(m.group(1)) * 60 + float(m.group(2))


def period_start(period: int) -> float:
    if period <= 4:
        return (period - 1) * QUARTER_SEC
    return 4 * QUARTER_SEC + (period - 5) * OVERTIME_SEC


def period_length(period: int) -> float:
    return QUARTER_SEC if period <= 4 else OVERTIME_SEC


def _int_or_none(v: Any) -> int | None:
    if v is None or v == "":
        return None
    return int(v)


@dataclass(frozen=True)
class Action:
    action_id: int
    action_number: int
    period: int
    clock_sec: float
    team_id: int  # NBA team id, 0 for game-level actions
    person_id: int
    player_name: str
    player_name_i: str
    location: str
    action_type: str
    sub_type: str
    description: str
    is_field_goal: bool
    shot_result: str
    shot_value: int | None
    shot_distance: int | None
    x_legacy: int | None
    y_legacy: int | None
    score_home: int | None
    score_away: int | None

    @property
    def elapsed_sec(self) -> float:
        return period_start(self.period) + period_length(self.period) - self.clock_sec


REQUIRED_ACTION_KEYS = {
    "actionId", "actionNumber", "period", "clock", "teamId", "personId", "playerName",
    "playerNameI", "location", "actionType", "subType", "description", "isFieldGoal",
    "shotResult", "shotValue", "scoreHome", "scoreAway",
}  # fmt: skip


def parse_actions(doc: dict[str, Any]) -> list[Action]:
    try:
        actions = doc["game"]["actions"]
    except (KeyError, TypeError) as exc:
        raise SchemaDriftError(f"playbyplayv3: no game.actions ({exc})") from exc
    out = []
    for a in actions:
        missing = REQUIRED_ACTION_KEYS - set(a)
        if missing:
            raise SchemaDriftError(f"playbyplayv3 action missing {sorted(missing)}")
        out.append(
            Action(
                action_id=int(a["actionId"]),
                action_number=int(a["actionNumber"]),
                period=int(a["period"]),
                clock_sec=parse_clock(a["clock"]),
                team_id=int(a["teamId"] or 0),
                person_id=int(a["personId"] or 0),
                player_name=str(a["playerName"] or ""),
                player_name_i=str(a["playerNameI"] or ""),
                location=str(a["location"] or ""),
                action_type=str(a["actionType"] or ""),
                sub_type=str(a["subType"] or ""),
                description=str(a["description"] or ""),
                is_field_goal=bool(a["isFieldGoal"]),
                shot_result=str(a["shotResult"] or ""),
                shot_value=_int_or_none(a.get("shotValue")),
                shot_distance=_int_or_none(a.get("shotDistance")),
                x_legacy=_int_or_none(a.get("xLegacy")),
                y_legacy=_int_or_none(a.get("yLegacy")),
                score_home=_int_or_none(a["scoreHome"]),
                score_away=_int_or_none(a["scoreAway"]),
            )
        )
    return out


@dataclass(frozen=True)
class RotationShift:
    team_id: int
    person_id: int
    in_sec: float
    out_sec: float


def parse_rotation(doc: dict[str, Any]) -> list[RotationShift]:
    shifts = []
    for name, df in parse_result_sets(doc).items():
        if df.empty:
            continue
        require_columns(df, {"TEAM_ID", "PERSON_ID", "IN_TIME_REAL", "OUT_TIME_REAL"}, name)
        rec: dict[Hashable, Any]
        for rec in df.to_dict("records"):
            shifts.append(
                RotationShift(
                    int(rec["TEAM_ID"]),
                    int(rec["PERSON_ID"]),
                    float(rec["IN_TIME_REAL"]) / 10,  # tenths of a second since tip-off
                    float(rec["OUT_TIME_REAL"]) / 10,
                )
            )
    return shifts


# ---------------------------------------------------------------- names


def norm_name(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


_SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}


def _strip_suffix(tokens: list[str]) -> list[str]:
    while len(tokens) > 1 and tokens[-1] in _SUFFIXES:
        tokens = tokens[:-1]
    return tokens


@dataclass
class TeamNames:
    """Resolves the names a feed uses for one team's players in one game.

    Exact names seen in the feed (or box score) win. Otherwise we match against box-score
    participants, ignoring suffixes ("Butler" = "Jimmy Butler III") and allowing an
    abbreviated first name ("Shel. Williams" = "Shelden Williams"). Every rule must leave
    exactly one candidate, or the name stays unresolved."""

    names: dict[str, set[int]] = field(default_factory=dict)
    people: list[tuple[int, str, str]] = field(default_factory=list)  # id, first, last (norm)

    def add(self, name: str, person_id: int) -> None:
        key = norm_name(name)
        if key:
            self.names.setdefault(key, set()).add(person_id)

    def add_person(self, person_id: int, first: str, last: str) -> None:
        last_tokens = _strip_suffix(norm_name(last).split())
        self.people.append((person_id, norm_name(first), " ".join(last_tokens)))

    def resolve(self, name: str) -> int | None:
        ids = self.names.get(norm_name(name), set())
        if len(ids) == 1:
            return next(iter(ids))
        if ids:
            return None  # ambiguous exact name: don't guess
        tokens = _strip_suffix(norm_name(name).split())
        if not tokens:
            return None
        last = " ".join(tokens)
        cands = {p for p, _, ln in self.people if ln == last}
        if not cands and len(tokens) > 1:
            first, last = tokens[0], " ".join(tokens[1:])
            cands = {p for p, fn, ln in self.people if ln == last and fn.startswith(first)}
        return next(iter(cands)) if len(cands) == 1 else None


def game_names(
    actions: Iterable[Action],
    side_of: dict[int, str],
    box_players: Mapping[str, Sequence[tuple[int, str, str]]],
) -> dict[str, TeamNames]:
    """Names by side ('h'/'v'): from the feed's own actions, then box-score participants
    ``(person_id, first_name, last_name)`` for names the feed never shows."""
    out = {"h": TeamNames(), "v": TeamNames()}
    from_feed: dict[str, set[str]] = {"h": set(), "v": set()}
    for a in actions:
        side = side_of.get(a.team_id)
        if side and a.person_id and a.player_name:
            for n in (a.player_name, a.player_name_i):
                out[side].add(n, a.person_id)
                from_feed[side].add(norm_name(n))
    for side, people in box_players.items():
        for pid, first, last in people:
            out[side].add_person(pid, first, last)
            for n in (last, f"{first[:1]}. {last}" if first else last, f"{first} {last}"):
                if norm_name(n) not in from_feed[side]:
                    out[side].add(n, pid)
    return out


# ---------------------------------------------------------------- stints


@dataclass
class Stint:
    period: int
    start_sec: float
    end_sec: float
    home: frozenset[int]
    away: frozenset[int]
    pts: dict[str, int] = field(default_factory=lambda: {"h": 0, "v": 0})
    fga: dict[str, int] = field(default_factory=lambda: {"h": 0, "v": 0})
    fta: dict[str, int] = field(default_factory=lambda: {"h": 0, "v": 0})
    oreb: dict[str, int] = field(default_factory=lambda: {"h": 0, "v": 0})
    tov: dict[str, int] = field(default_factory=lambda: {"h": 0, "v": 0})

    @property
    def empty(self) -> bool:
        stats = (self.pts, self.fga, self.fta, self.oreb, self.tov)
        return self.end_sec == self.start_sec and not any(sum(d.values()) for d in stats)

    def possessions(self) -> float:
        def side(s: str) -> float:
            return self.fga[s] - self.oreb[s] + self.tov[s] + 0.44 * self.fta[s]

        return round(max(0.0, (side("h") + side("v")) / 2), 2)


@dataclass
class StintResult:
    stints: list[Stint]
    lineup_source: str
    final_score: dict[str, int]


def _side(a: Action, side_of: dict[int, str]) -> str | None:
    if a.location in ("h", "v"):
        return a.location
    return side_of.get(a.team_id) or side_of.get(a.person_id)


def _is_player_action(a: Action, roster: dict[str, set[int]], side: str | None) -> bool:
    return side is not None and a.person_id in roster[side]


def infer_starters(
    actions: Sequence[Action],
    period: int,
    side_of: dict[int, str],
    roster: dict[str, set[int]],
    names: dict[str, TeamNames],
) -> dict[str, set[int]]:
    seen: dict[str, set[int]] = {"h": set(), "v": set()}
    starters: dict[str, set[int]] = {"h": set(), "v": set()}
    for a in actions:
        if a.period != period:
            continue
        side = _side(a, side_of)
        if a.action_type == "Substitution" and side:
            m = _SUB.match(a.description)
            incoming = names[side].resolve(m.group("incoming")) if m else None
            if a.person_id and a.person_id not in seen[side]:
                starters[side].add(a.person_id)  # subbed out before doing anything else
                seen[side].add(a.person_id)
            if incoming is not None:
                seen[side].add(incoming)  # first appearance is coming on: not a starter
            continue
        if _is_player_action(a, roster, side) and side and a.person_id not in seen[side]:
            seen[side].add(a.person_id)
            starters[side].add(a.person_id)
    return starters


def rotation_starters(
    shifts: Sequence[RotationShift], period: int, side_of: dict[int, str]
) -> dict[str, set[int]]:
    t = period_start(period)
    out: dict[str, set[int]] = {"h": set(), "v": set()}
    for sh in shifts:
        side = side_of.get(sh.team_id)
        if side and sh.in_sec <= t + 0.05 and sh.out_sec > t + 0.05:
            out[side].add(sh.person_id)
    return out


def build_stints(
    actions: Sequence[Action],
    side_of: dict[int, str],
    roster: dict[str, set[int]],
    names: dict[str, TeamNames],
    shifts: Sequence[RotationShift] | None = None,
) -> StintResult:
    """Replay the feed into stints. Without ``shifts`` period starters are inferred from the
    feed; with them, starters come from ``gamerotation``. Raises ``StintError`` if any lineup
    is not five players or a substitution contradicts the lineup."""
    periods = sorted({a.period for a in actions if a.period > 0})
    if not periods:
        raise StintError("no periods in feed")
    stints: list[Stint] = []
    score = {"h": 0, "v": 0}
    last_miss_side: str | None = None
    for period in periods:
        starters = (
            rotation_starters(shifts, period, side_of)
            if shifts is not None
            else infer_starters(actions, period, side_of, roster, names)
        )
        for s in ("h", "v"):
            if len(starters[s]) != 5:
                raise StintError(f"period {period}: {len(starters[s])} starters for side {s}")
        on = {s: set(starters[s]) for s in ("h", "v")}
        t0 = period_start(period)
        cur = Stint(period, t0, t0, frozenset(on["h"]), frozenset(on["v"]))
        last_miss_side = None
        for a in (x for x in actions if x.period == period):
            side = _side(a, side_of)
            t = a.elapsed_sec
            if a.action_type == "Substitution":
                if side is None:
                    raise StintError(f"action {a.action_id}: substitution without a team")
                m = _SUB.match(a.description)
                if not m:
                    raise StintError(f"action {a.action_id}: unparsed {a.description!r}")
                incoming = names[side].resolve(m.group("incoming"))
                if incoming is None and shifts is not None:
                    incoming = _incoming_from_rotation(shifts, side_of, side, on[side], t)
                if incoming is None:
                    raise StintError(
                        f"action {a.action_id}: cannot resolve {m.group('incoming')!r}"
                    )
                if a.person_id not in on[side] or incoming in on[side]:
                    raise StintError(f"action {a.action_id}: substitution contradicts lineup")
                cur.end_sec = t
                if not cur.empty:
                    stints.append(cur)
                on[side].discard(a.person_id)
                on[side].add(incoming)
                cur = Stint(period, t, t, frozenset(on["h"]), frozenset(on["v"]))
                continue
            cur.end_sec = max(cur.end_sec, t)
            if a.score_home is not None and a.score_away is not None:
                cur.pts["h"] += a.score_home - score["h"]
                cur.pts["v"] += a.score_away - score["v"]
                score = {"h": a.score_home, "v": a.score_away}
            if side is None:
                continue
            if a.is_field_goal and a.action_type in ("Made Shot", "Missed Shot"):
                cur.fga[side] += 1
                last_miss_side = side if a.action_type == "Missed Shot" else None
            elif a.action_type == "Free Throw":
                cur.fta[side] += 1
                m_ft = _FT_OF.search(a.sub_type or a.description)
                last_of_trip = m_ft is None or m_ft.group(1) == m_ft.group(2)
                missed = a.description.upper().startswith("MISS")
                last_miss_side = side if (missed and last_of_trip) else None
            elif a.action_type == "Rebound":
                if last_miss_side == side:
                    cur.oreb[side] += 1
                last_miss_side = None
            elif a.action_type == "Turnover":
                cur.tov[side] += 1
        cur.end_sec = period_start(period) + period_length(period)
        if not cur.empty:
            stints.append(cur)
    return StintResult(stints, "rotation" if shifts is not None else "pbp", score)


def _incoming_from_rotation(
    shifts: Sequence[RotationShift],
    side_of: dict[int, str],
    side: str,
    on: set[int],
    t: float,
) -> int | None:
    cands = {
        sh.person_id
        for sh in shifts
        if side_of.get(sh.team_id) == side
        and abs(sh.in_sec - t) <= ROTATION_TOLERANCE_SEC
        and sh.person_id not in on
    }
    return next(iter(cands)) if len(cands) == 1 else None
