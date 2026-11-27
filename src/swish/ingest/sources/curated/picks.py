"""Load ``data/curated/picks/pick_movements.yaml`` into ``assets.pick_movements``."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import delete, insert, select, text
from sqlalchemy.orm import Session

from swish.db.models.assets import PickMovement
from swish.db.models.ref import Source
from swish.ingest.sources.curated.common import Issue, is_url


@dataclass(frozen=True)
class Movement:
    transaction_date: date | None
    to_team: str
    from_team: str | None
    original_team: str | None
    draft_year: int | None
    round: int | None
    quantity: int | None
    is_swap: bool
    description: str
    protection: str | None
    source_url: str
    protection_source_url: str | None = None


def parse(path: Path) -> tuple[list[Movement], list[Issue]]:
    doc: dict[str, Any] = yaml.safe_load(path.read_text()) or {}
    out: list[Movement] = []
    issues: list[Issue] = []
    for i, tr in enumerate(doc.get("trades", [])):
        where = f"trades[{i}]"
        teams = set(tr.get("teams") or [])
        day, url = tr.get("date"), tr.get("source_url")
        # an undated trade must say so explicitly (date: null plus date_note)
        if day is None and not tr.get("date_note"):
            issues.append(Issue("block", where, "date missing: give it, or date: null + date_note"))
            continue
        if (day is not None and not isinstance(day, date)) or not is_url(url) or len(teams) < 2:
            issues.append(Issue("block", where, "needs date, source_url and two or more teams"))
            continue
        for j, p in enumerate(tr.get("picks") or []):
            w = f"{where}.picks[{j}]"
            to, frm, orig = p.get("to"), p.get("from"), p.get("original")
            year, rnd = p.get("year"), p.get("round")
            if to not in teams or (frm is not None and frm not in teams) or frm == to:
                issues.append(Issue("block", w, "to/from must be distinct parties to the trade"))
                continue
            if len(teams) == 2 and frm is None:
                issues.append(Issue("block", w, "two-team trade: the sending team is known"))
                continue
            if orig is not None and orig in teams:
                issues.append(Issue("block", w, "original is only for teams outside the trade"))
                continue
            if "round" not in p:
                issues.append(Issue("block", w, "round required (null only if the page omits it)"))
                continue
            if rnd not in (1, 2, None) or (year is not None and not 2000 <= year <= 2040):
                issues.append(
                    Issue("block", w, "round must be 1, 2 or null; year 2000-2040 or null")
                )
                continue
            if year is not None and day is not None and year < day.year:
                issues.append(Issue("block", w, "a pick can't be from a draft before the trade"))
                continue
            psrc = p.get("protection_source")
            if psrc is not None and (not is_url(psrc) or not p.get("protection")):
                issues.append(Issue("block", w, "protection_source needs a URL and protection"))
                continue
            desc = str(p.get("description") or "").strip()
            if not desc:
                issues.append(Issue("block", w, "description (verbatim) required"))
                continue
            out.append(
                Movement(
                    day, to, frm, orig, year, rnd,
                    None if p.get("quantity", 1) is None else int(p.get("quantity", 1)),
                    bool(p.get("swap", False)), desc, p.get("protection"), url, psrc,
                )
            )  # fmt: skip
    return out, issues


def load(session: Session, movements: list[Movement]) -> int:
    source_id = session.execute(
        select(Source.source_id).filter_by(source_key="curated")
    ).scalar_one()
    rows = session.execute(
        text(
            "SELECT abbreviation, franchise_id FROM ref.teams "
            " WHERE upper_inf(valid_during) OR upper(valid_during) > current_date"
        )
    ).all()
    fid = {str(a): int(f) for a, f in rows}

    def f(abbr: str | None) -> int | None:
        if abbr is None:
            return None
        if abbr not in fid:
            raise LookupError(f"unknown team abbreviation {abbr}")
        return fid[abbr]

    values = [
        {
            "transaction_date": m.transaction_date, "draft_year": m.draft_year, "round": m.round,
            "quantity": m.quantity, "is_swap": m.is_swap,
            "original_franchise_id": f(m.original_team), "from_franchise_id": f(m.from_team),
            "to_franchise_id": f(m.to_team), "description": m.description,
            "protection": m.protection, "source_url": m.source_url, "source_id": source_id,
            "protection_source_url": m.protection_source_url,
        }
        for m in movements
    ]  # fmt: skip
    session.execute(delete(PickMovement))
    if values:
        session.execute(insert(PickMovement).values(values))
    return len(values)
