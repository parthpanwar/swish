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


class DeadMoney(BaseModel):
    player: str
    kind: str
    amount: int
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
    dead_money: list[DeadMoney] = []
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


class ContractValue(BaseModel):
    kind: Literal["predicted"] = "predicted"
    season_label: str
    salary: int
    market_value: int
    surplus: int
    surplus_low: int
    surplus_high: int
    par: float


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
    contract: ContractValue | None = None  # 2026-27 contract surplus (predicted)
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


# --- Trade desk -------------------------------------------------------------------------------

NumberKind = Literal["observed", "assumed", "predicted", "simulated", "missing"]


class TradePick(BaseModel):
    original: str
    year: int
    round: int


class TradeSide(BaseModel):
    team: str
    players: list[int] = []
    picks: list[TradePick] = []
    cash: int = 0
    stored_tpe: int = 0  # dollars; a trade exception held from an earlier trade


class TradeRequest(BaseModel):
    season: int | None = None
    sides: list[TradeSide]


class TpeOption(BaseModel):
    exception: str
    section: str
    max_incoming: int
    apron: str | None
    allowed: bool
    reason: str


class CashCheck(BaseModel):
    limit: int
    used_after: int
    legal: bool
    reason: str


class TeamLegality(BaseModel):
    legal: bool
    status: Literal["legal", "illegal", "uncertain"]
    covered_by: str | None
    outgoing: int
    incoming: int
    pre_salary: int
    post_salary: int
    options: list[TpeOption]
    notes: list[str]
    cash: CashCheck | None
    salary_range_note: str | None


class AssetPlayer(BaseModel):
    player_id: int
    player: str
    salary: int | None
    par: float | None
    surplus_2026: int | None
    surplus_low: int | None
    surplus_high: int | None
    kind: NumberKind


class AssetPick(BaseModel):
    original: str
    year: int
    round: int
    par4: float
    par4_p10: float | None = None
    par4_p90: float | None = None
    expected_slot: float | None = None
    kind: NumberKind
    basis: str


class Assets(BaseModel):
    players: list[AssetPlayer]
    picks: list[AssetPick]
    cash: int


class TeamValue(BaseModel):
    receives: Assets
    sends: Assets
    surplus_change_2026: int
    par_change: float
    pick_par4_change: float


class PickCheck(BaseModel):
    team: str
    pick: str
    status: Literal["ok", "not_held", "uncertain", "encumbered"]
    detail: str


class TradeEvaluation(BaseModel):
    season_id: int
    issues: list[str]
    legality: dict[str, TeamLegality]
    value: dict[str, TeamValue]
    pick_checks: list[PickCheck]
    not_checked: list[str]


class SimTeam(BaseModel):
    abbreviation: str
    name: str
    conference: str
    strength_mean: float
    strength_sd: float
    wins_mean: float
    wins_p10: float
    wins_p90: float
    p_playoffs: float
    p_finals: float
    p_title: float
    pick_dist: list[float]
    pick_expected_slot: float
    pick_par4: float


class SeasonSim(BaseModel):
    kind: Literal["simulated"] = "simulated"
    run_id: int
    season_id: int
    season_label: str
    as_of: str
    iterations: int
    notes: list[str]
    teams: list[SimTeam]


class SearchAsset(BaseModel):
    player_id: int
    name: str
    salary: int
    value: int


class TradePackage(BaseModel):
    send: list[SearchAsset]
    receive: list[SearchAsset]
    value_change: int
    partner_value_change: int
    legal_us: bool
    legal_them: bool
    covered_by: dict[str, str | None]
    status: str


class TradeSearch(BaseModel):
    kind: Literal["predicted"] = "predicted"
    us: str
    them: str
    season_id: int
    packages: list[TradePackage]
    skipped_unpriced: list[str]
    alphas: dict[str, float]
    objective: str


class FranchiseSeason(BaseModel):
    abbr: str
    season_id: int
    horizon: int
    wins_p10: float
    wins_p50: float
    wins_p90: float
    p_winning_record: float
    strength_mean: float
    roster_retained: float
    speculative: bool


class FranchiseSim(BaseModel):
    kind: Literal["simulated"] = "simulated"
    team: str
    iterations: int
    seasons: int
    resign_p: float
    notes: list[str]
    rows: list[FranchiseSeason]


class GmQuestion(BaseModel):
    question: str


class GmToolCall(BaseModel):
    tool: str
    args: dict[str, object]
    result_preview: str
    result: object = None


class GmAnswer(BaseModel):
    question: str
    answer: str
    grounded: bool
    repaired: bool
    removed_sentences: int
    ungrounded: list[str]
    tool_calls: list[GmToolCall]
    model: str
    seconds: float


class PickHeld(BaseModel):
    year: int
    round: int
    original: str
    holder: str
    status: str
    assumed_own: bool
    protection: str | None
    movement_ids: list[int]
    note: str | None


class PickMove(BaseModel):
    movement_id: int
    date: str | None
    to: str
    sender: str | None
    original: str | None
    description: str


class TeamPicks(BaseModel):
    kind: Literal["observed"] = "observed"
    team: str
    coverage: str
    holds: list[PickHeld]  # own picks still held plus others' picks held
    owed: list[PickHeld]  # own picks now held by another team
    swaps_received: list[PickMove]
    swaps_given: list[PickMove]
    conditional_received: list[PickMove]
    conditional_given: list[PickMove]  # e.g. "least favorable of CLE, MIN and UTA" sent away
    unresolved_received: list[PickMove]


class ArchetypeGap(BaseModel):
    archetype_id: int
    label: str
    team_share: float
    contender_share: float
    gap: float


class TargetCandidate(BaseModel):
    player_id: int
    player: str
    team: str
    archetype: str
    membership: float
    surplus_2026: int
    salary_2026: int


class TradeTargets(BaseModel):
    kind: Literal["predicted"] = "predicted"
    team: str
    contenders: list[str]
    gaps: list[ArchetypeGap]
    candidates: list[TargetCandidate]
    note: str


class CapException(BaseModel):
    name: str
    amount: int
    usable: int
    status: Literal["available", "partial", "unavailable", "uncertain"]
    section: str
    reason: str


class TeamExceptions(BaseModel):
    team: str
    season_label: str
    payroll_estimate: int
    payroll_low: int
    payroll_high: int
    exceptions: list[CapException]
    not_tracked: list[str]


class ImpactValue(BaseModel):
    before: float
    after: float
    change: float


class TradeImpact(BaseModel):
    kind: Literal["simulated"] = "simulated"
    iterations: int
    teams: dict[str, dict[str, ImpactValue]]
