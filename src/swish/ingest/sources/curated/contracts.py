"""Curated contract ledger -> ``finance.player_contracts`` + ``finance.contract_years``.

Format: ``data/curated/contracts/*.csv``, one row per contract-season (see README there).
Players and teams are identified by NBA Stats ids, never by name. Every row needs a source URL.

Public reporting usually gives a contract's length, headline value and options, but rarely its
season-by-season salaries. So salaries are optional: a blank means "not reported", and the
ledger never holds an estimate. Rounded figures (e.g. "$9MM") are marked ``rounded``.

The ledger is the source of truth: a load replaces all curated contracts in one transaction, and
nothing is written if any blocking issue is found.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from sqlalchemy import delete, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from swish.db.models.finance import (
    CONTRACT_TYPES,
    OPTION_DECISIONS,
    OPTION_TYPES,
    SALARY_PRECISION,
    SIGNED_VIA,
    ContractYear,
    PlayerContract,
)
from swish.db.models.ref import Franchise, PlayerIdMap, Season
from swish.ingest.sources.curated.common import Issue, is_url
from swish.seasons import season_id_from_label, season_label

COLUMNS = (
    "contract_key",
    "nba_person_id",
    "nba_team_id",
    "signed_date",
    "contract_type",
    "signed_via",
    "reported_total_value",
    "term_known",
    "season",
    "base_salary",
    "salary_precision",
    "cap_hit",
    "guaranteed_amount",
    "guarantee_date",
    "option_type",
    "option_decision",
    "trade_kicker_pct",
    "recorded_on",
    "source_url",
    "notes",
)
REQUIRED = (
    "contract_key",
    "nba_person_id",
    "nba_team_id",
    "contract_type",
    "signed_via",
    "term_known",
    "season",
    "source_url",
)
CONTRACT_LEVEL = (
    "nba_person_id",
    "nba_team_id",
    "signed_date",
    "contract_type",
    "signed_via",
    "reported_total_value",
    "term_known",
    "recorded_on",
)
MAX_SHARE_OF_CAP = 0.35  # the largest standard maximum salary is 35% of the cap
TOTAL_TOLERANCE = 0.05  # headline totals are rounded ("$18 million")


@dataclass(frozen=True)
class YearRow:
    line: int
    season_id: int
    base_salary: int | None
    salary_precision: str | None
    cap_hit: int | None
    guaranteed_amount: int | None
    guarantee_date: date | None
    option_type: str
    option_decision: str | None
    trade_kicker_pct: float | None
    source_url: str


@dataclass
class ContractRecord:
    contract_key: str
    nba_person_id: str
    nba_team_id: str
    signed_date: date | None
    contract_type: str
    signed_via: str
    reported_total_value: int | None
    term_known: bool
    recorded_on: date | None
    source_url: str
    notes: str | None
    years: list[YearRow]


def _int(v: str) -> int:
    return int(v.replace(",", "").replace("_", "").strip())


def _opt_int(v: str | None) -> int | None:
    return _int(v) if v and v.strip() else None


def _date(v: str) -> date:
    return date.fromisoformat(v.strip())


def _opt_date(v: str | None) -> date | None:
    return _date(v) if v and v.strip() else None


def _bool(v: str) -> bool:
    value = v.strip().lower()
    if value not in ("true", "false"):
        raise ValueError(f"expected true/false, got {v!r}")
    return value == "true"


def _year(r: dict[str, str], line: int) -> YearRow:
    return YearRow(
        line=line,
        season_id=season_id_from_label(r["season"].strip()),
        base_salary=_opt_int(r.get("base_salary")),
        salary_precision=(r.get("salary_precision") or "").strip() or None,
        cap_hit=_opt_int(r.get("cap_hit")),
        guaranteed_amount=_opt_int(r.get("guaranteed_amount")),
        guarantee_date=_opt_date(r.get("guarantee_date")),
        option_type=(r.get("option_type") or "none").strip(),
        option_decision=(r.get("option_decision") or "").strip() or None,
        trade_kicker_pct=float(r["trade_kicker_pct"]) if r.get("trade_kicker_pct") else None,
        source_url=r["source_url"].strip(),
    )


def _check_year(yr: YearRow, w: str) -> list[Issue]:
    issues: list[Issue] = []
    if not is_url(yr.source_url):
        issues.append(Issue("block", w, "source_url must be an http(s) URL"))
    if yr.option_type not in OPTION_TYPES:
        issues.append(Issue("block", w, f"option_type must be one of {OPTION_TYPES}"))
    if yr.option_decision is not None:
        if yr.option_decision not in OPTION_DECISIONS:
            issues.append(Issue("block", w, f"option_decision must be one of {OPTION_DECISIONS}"))
        if yr.option_type == "none":
            issues.append(Issue("block", w, "option_decision given for a season with no option"))
    if (yr.base_salary is None) != (yr.salary_precision is None):
        issues.append(Issue("block", w, "base_salary and salary_precision go together"))
    if yr.salary_precision is not None and yr.salary_precision not in SALARY_PRECISION:
        issues.append(Issue("block", w, f"salary_precision must be one of {SALARY_PRECISION}"))
    if any(v is not None and v < 0 for v in (yr.base_salary, yr.cap_hit)):
        issues.append(Issue("block", w, "salaries cannot be negative"))
    if yr.guaranteed_amount is not None and (
        yr.base_salary is None or not 0 <= yr.guaranteed_amount <= yr.base_salary
    ):
        issues.append(Issue("block", w, "guaranteed_amount must be between 0 and base_salary"))
    return issues


def read(paths: list[Path]) -> tuple[list[ContractRecord], list[Issue]]:
    issues: list[Issue] = []
    rows_by_key: dict[str, list[tuple[str, int, dict[str, str]]]] = defaultdict(list)
    for path in paths:
        with path.open(newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            header = tuple(reader.fieldnames or ())
            if header != COLUMNS:
                issues.append(Issue("block", path.name, f"header must be exactly {COLUMNS}"))
                continue
            for line, row in enumerate(reader, start=2):
                where = f"{path.name}:{line}"
                missing = [c for c in REQUIRED if not (row.get(c) or "").strip()]
                if missing:
                    issues.append(Issue("block", where, f"missing {missing}"))
                    continue
                rows_by_key[row["contract_key"].strip()].append((path.name, line, row))

    records: list[ContractRecord] = []
    for key, rows in rows_by_key.items():
        first = rows[0][2]
        where = f"contract {key}"
        for c in CONTRACT_LEVEL:
            values = {(r.get(c) or "").strip() for _, _, r in rows}
            if len(values) > 1:
                issues.append(Issue("block", where, f"'{c}' differs between its rows: {values}"))
        try:
            rec = ContractRecord(
                contract_key=key,
                nba_person_id=str(_int(first["nba_person_id"])),
                nba_team_id=str(_int(first["nba_team_id"])),
                signed_date=_opt_date(first.get("signed_date")),
                contract_type=first["contract_type"].strip(),
                signed_via=first["signed_via"].strip(),
                reported_total_value=_opt_int(first.get("reported_total_value")),
                term_known=_bool(first["term_known"]),
                recorded_on=_opt_date(first.get("recorded_on")),
                source_url=first["source_url"].strip(),
                notes=(first.get("notes") or "").strip() or None,
                years=[],
            )
        except ValueError as exc:
            issues.append(Issue("block", where, f"bad value: {exc}"))
            continue
        if rec.contract_type not in CONTRACT_TYPES:
            issues.append(Issue("block", where, f"contract_type must be one of {CONTRACT_TYPES}"))
        if rec.signed_via not in SIGNED_VIA:
            issues.append(Issue("block", where, f"signed_via must be one of {SIGNED_VIA}"))
        for fname, line, r in rows:
            w = f"{fname}:{line}"
            try:
                yr = _year(r, line)
            except ValueError as exc:
                issues.append(Issue("block", w, f"bad value: {exc}"))
                continue
            issues.extend(_check_year(yr, w))
            rec.years.append(yr)
        rec.years.sort(key=lambda y: y.season_id)
        issues.extend(_check_contract(rec, where))
        records.append(rec)
    return records, issues


def _check_contract(rec: ContractRecord, where: str) -> list[Issue]:
    issues: list[Issue] = []
    seasons = [y.season_id for y in rec.years]
    if len(set(seasons)) != len(seasons):
        issues.append(Issue("block", where, "a season appears twice"))
    elif seasons and seasons != list(range(seasons[0], seasons[0] + len(seasons))):
        issues.append(Issue("block", where, f"seasons are not consecutive: {seasons}"))
    if seasons and rec.signed_date and rec.signed_date > date(seasons[0] + 1, 6, 30):
        issues.append(Issue("block", where, "signed after its first season ended"))
    seen_option = False
    for y in rec.years:
        if y.option_type != "none":
            seen_option = True
        elif seen_option:
            issues.append(Issue("flag", where, "a non-option season follows an option season"))
            break
    known = [y.base_salary for y in rec.years if y.base_salary is not None]
    if rec.reported_total_value and rec.term_known and len(known) == len(rec.years):
        total = sum(known)
        if abs(total - rec.reported_total_value) > TOTAL_TOLERANCE * rec.reported_total_value:
            issues.append(
                Issue(
                    "flag",
                    where,
                    f"season salaries sum to {total:,} but the reported total is "
                    f"{rec.reported_total_value:,}",
                )
            )
    if rec.signed_date is None and rec.recorded_on is None:
        issues.append(
            Issue("flag", where, "no signed_date or recorded_on: excluded from backtests")
        )
    return issues


def validate_against_db(session: Session, records: list[ContractRecord]) -> list[Issue]:
    """Checks that need the database: id resolution, cap ceilings, overlapping contracts."""
    issues: list[Issue] = []
    players = {
        k: v
        for k, v in session.execute(
            select(PlayerIdMap.provider_key, PlayerIdMap.player_id).where(
                PlayerIdMap.provider == "nba_stats"
            )
        )
    }
    teams = {str(k) for k in session.scalars(select(Franchise.nba_team_id)) if k is not None}
    caps = {
        s: v
        for s, v in session.execute(
            text(
                "SELECT season_id, value_usd FROM finance.cba_parameters "
                "WHERE parameter = 'salary_cap'"
            )
        )
    }
    covered: dict[tuple[str, int], str] = {}
    for rec in records:
        where = f"contract {rec.contract_key}"
        if rec.nba_person_id not in players:
            issues.append(
                Issue("block", where, f"NBA person id {rec.nba_person_id} not in ref.players")
            )
        if rec.nba_team_id not in teams:
            issues.append(
                Issue("block", where, f"NBA team id {rec.nba_team_id} not a known franchise")
            )
        for y in rec.years:
            cap = caps.get(y.season_id)
            if cap is None or y.cap_hit is None:
                pass
            elif y.cap_hit > cap:
                issues.append(
                    Issue("block", f"{where} {y.season_id}", "cap hit exceeds the whole salary cap")
                )
            elif y.cap_hit > MAX_SHARE_OF_CAP * cap * 1.05:
                # Above 35% of the cap is possible only via the 105%-of-prior-salary rule.
                issues.append(
                    Issue("flag", f"{where} {y.season_id}", "cap hit above 35% of the cap")
                )
            if y.option_decision == "declined":
                continue  # a declined option season is never paid, so it overlaps nothing
            other = covered.get((rec.nba_person_id, y.season_id))
            if other:
                issues.append(
                    Issue(
                        "flag",
                        f"{where} {y.season_id}",
                        f"player also has contract {other} in this season (waived/stretched?)",
                    )
                )
            covered[(rec.nba_person_id, y.season_id)] = rec.contract_key
    return issues


def load(
    session: Session, records: list[ContractRecord], source_id: int, run_id: int | None
) -> tuple[int, int]:
    """Replace all curated contracts with ``records``. Returns (contracts, contract-years)."""
    players = {
        k: v
        for k, v in session.execute(
            select(PlayerIdMap.provider_key, PlayerIdMap.player_id).where(
                PlayerIdMap.provider == "nba_stats"
            )
        )
    }
    franchises = {
        str(k): v for k, v in session.execute(select(Franchise.nba_team_id, Franchise.franchise_id))
    }
    # Future seasons on contracts need ref.seasons rows before contract_years can reference them.
    for season_id in sorted({y.season_id for rec in records for y in rec.years}):
        session.execute(
            insert(Season)
            .values(season_id=season_id, label=season_label(season_id))
            .on_conflict_do_nothing(index_elements=["season_id"])
        )
    session.execute(delete(PlayerContract).where(PlayerContract.source_id == source_id))
    n_years = 0
    for rec in records:
        recorded = rec.recorded_on or rec.signed_date
        recorded_at = (
            datetime(recorded.year, recorded.month, recorded.day, tzinfo=UTC) if recorded else None
        )
        contract = PlayerContract(
            contract_key=rec.contract_key,
            player_id=players[rec.nba_person_id],
            signing_franchise_id=franchises[rec.nba_team_id],
            signed_date=rec.signed_date,
            contract_type=rec.contract_type,
            signed_via=rec.signed_via,
            recorded_at=recorded_at,
            reported_total_value=rec.reported_total_value,
            term_known=rec.term_known,
            source_url=rec.source_url,
            notes=rec.notes,
            source_id=source_id,
            ingestion_run_id=run_id,
        )
        session.add(contract)
        session.flush()
        for y in rec.years:
            session.add(
                ContractYear(
                    contract_id=contract.contract_id,
                    season_id=y.season_id,
                    base_salary=y.base_salary,
                    salary_precision=y.salary_precision,
                    cap_hit=y.cap_hit,
                    guaranteed_amount=y.guaranteed_amount,
                    guarantee_date=y.guarantee_date,
                    option_type=y.option_type,
                    option_decision=y.option_decision,
                    trade_kicker_pct=y.trade_kicker_pct,
                )
            )
            n_years += 1
    session.flush()
    return len(records), n_years
