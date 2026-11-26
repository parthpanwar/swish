"""Response models. Every money figure says what kind of number it is (docs/08 §8.1):
``observed`` (a reported term), ``assumed`` (the labelled assumption layer, with a range) or
``missing``. Box-score figures are observed; per-game and percentages are derived from them."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

ValueKind = Literal["observed", "assumed", "missing"]


class Threshold(BaseModel):
    name: str
    value: int
    # below: the high end of the range is under it; above: the low end is over it.
    status: Literal["below", "above", "uncertain", "unknown"]


class Team(BaseModel):
    abbreviation: str
    name: str
    payroll_estimate: int | None
    payroll_low: int | None
    payroll_high: int | None
    roster_size: int
    missing_salaries: int
    thresholds: list[Threshold]


class PayrollLine(BaseModel):
    player_id: int | None
    player: str
    roster_status: str
    kind: ValueKind
    method: str | None
    estimate: int | None
    low: int | None
    high: int | None
    basis: str | None
    source_url: str | None


class Payroll(BaseModel):
    team: str
    abbreviation: str
    season_id: int
    season_label: str
    roster_as_of: str
    lines: list[PayrollLine]
    total_estimate: int
    total_low: int
    total_high: int
    observed_total: int
    assumed_total: int
    dead_money_total: int
    missing: int
    thresholds: list[Threshold]
    excludes: list[str]


class PlayerHit(BaseModel):
    player_id: int
    name: str
    from_year: int | None
    to_year: int | None
    team: str | None  # current roster team abbreviation, if on a roster


class SeasonLine(BaseModel):
    season_id: int
    season_label: str
    season_type: str
    teams: str  # e.g. "BKN" or "TOT (BKN, NYK)"
    gp: int | None
    min: float | None
    pts: int | None
    reb: int | None
    ast: int | None
    stl: int | None
    blk: int | None
    tov: int | None
    fgm: int | None
    fga: int | None
    fg3m: int | None
    fg3a: int | None
    ftm: int | None
    fta: int | None
    ts_pct: float | None
    usg_pct: float | None
    net_rating: float | None


class PlayType(BaseModel):
    play_type: str
    type_grouping: str
    team: str
    poss: int | None
    poss_pct: float | None
    ppp: float | None
    percentile: float | None
    quality_flag: str


class Matchup(BaseModel):
    opponent_id: int
    opponent: str
    gp: int | None
    partial_poss: float | None
    matchup_sec: float | None
    player_pts: int | None
    fgm: int | None
    fga: int | None
    quality_flag: str


class ArchetypeShare(BaseModel):
    archetype_id: int
    label: str | None
    label_status: str
    membership: float


class Comparable(BaseModel):
    player_id: int
    name: str
    season_id: int
    season_label: str
    rank: int
    distance: float
    most_alike: list[dict[str, object]]
    most_different: list[dict[str, object]]


class Rating(BaseModel):
    season_id: int
    season_label: str
    o: float
    d: float
    net: float
    se_o: float | None
    se_d: float | None
    possessions: float


class Undervaluation(BaseModel):
    season_id: int
    season_label: str
    value: float
    conventional: float
    undervaluation: float
    percentile: float
    drivers: list[dict[str, object]]


class Player(BaseModel):
    player_id: int
    name: str
    birth_date: str | None
    height_in: float | None
    weight_lb: int | None
    draft_year: int | None
    draft_round: int | None
    draft_number: int | None
    from_year: int | None
    to_year: int | None
    team: str | None
    roster_status: str | None
    seasons: list[SeasonLine]
    play_types_season: int | None
    play_types: list[PlayType]
    matchups_season: int | None
    guarded_by: list[Matchup]  # defenders who guarded this player most
    guarding: list[Matchup]  # players this player guarded most
    archetype_season: int | None = None
    archetypes: list[ArchetypeShare] = []  # soft memberships, highest first
    similar_season: int | None = None
    similar: list[Comparable] = []  # nearest player-seasons of other players
    ratings: list[Rating] = []  # SWISH-RAPM windows (production model), newest first
    undervaluation: list[Undervaluation] = []  # production model, newest first
    profile_season: int | None = None
    profile: dict[str, float] = {}  # latest qualified season's within-season feature z-scores


class MapPoint(BaseModel):
    player_id: int
    name: str
    x: float
    y: float
    archetype_id: int
    membership: float


class ArchetypeInfo(BaseModel):
    archetype_id: int
    label: str | None
    label_status: str
    size: int
    top_features: list[dict[str, float | str]]


class ArchetypeMap(BaseModel):
    season_id: int
    season_label: str
    seasons: list[int]
    projection: str
    archetypes: list[ArchetypeInfo]
    points: list[MapPoint]
