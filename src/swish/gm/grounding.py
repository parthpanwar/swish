"""Grounding validator (docs/05 §5.12): before an answer is returned, every numeric token must
match a value in that turn's tool results (or the user's question), and every real player's
name must be one a tool returned.

**Numbers:** a token like ``$30.3M``, ``30.3 million``, ``57.7``, ``14%`` or ``-6.4`` is read
with its precision. It matches a tool value v if it equals v, v / 1e6 (money in millions),
v x 100 (a share as a percent) or v / 1000 (thousands), within half a unit of its last printed
digit. Season labels ("2026-27") and years match season ids and labels in the results.

**Names:** any run of capitalised words that is a known player's full name must appear in a
tool result. Team and place names aren't player names, so they're never flagged.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

NUM = re.compile(
    r"(?<![\w.])(?P<neg>[-\u2212])?\$?(?P<n>\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)"
    r"\s*(?P<unit>%|M\b|m\b|million\b|B\b|billion\b|K\b|k\b|thousand\b)?"
)
SEASON = re.compile(r"\b(19|20)\d{2}[-\u2013](\d{2})\b")
# statistical labels, not data claims: "90th percentile", "10th-90th", "80% interval/band/range"
LABELS = re.compile(
    r"\b\d{1,2}(?:st|nd|rd|th)(?:[-\u2013 ]+(?:to )?\d{1,2}(?:st|nd|rd|th))?\s*percentiles?\b"
    r"|\b\d{1,2}(?:st|nd|rd|th)\b(?=[-\u2013]\d{1,2}(?:st|nd|rd|th)\s*percentile)"
    r"|\b\d{2}\s?%\s*(?:prediction |confidence |credible )?(?:interval|band|range)s?\b",
    re.IGNORECASE,
)
SCALE = {"m": 1e6, "million": 1e6, "b": 1e9, "billion": 1e9, "k": 1e3, "thousand": 1e3}
CAPS = re.compile(
    r"\b(?:[A-Z][\w'\u2019.-]+(?:\s+(?:[A-Z][\w'\u2019.-]+|Jr\.|Sr\.|II|III|IV)){1,3})"
)


@dataclass
class Report:
    ok: bool
    numbers_checked: int
    ungrounded_numbers: list[str] = field(default_factory=list)
    ungrounded_names: list[str] = field(default_factory=list)


def _walk(x: Any, nums: list[float], strs: list[str]) -> None:
    if isinstance(x, bool) or x is None:
        return
    if isinstance(x, int | float):
        nums.append(float(x))
    elif isinstance(x, str):
        strs.append(x)
        for m in NUM.finditer(x):
            v = float(m.group("n").replace(",", ""))
            if m.group("neg"):  # "-$6.15M" in a formatted tool result is negative
                v = -v
            nums.append(v)
            nums.append(v * SCALE.get((m.group("unit") or "").lower(), 1.0))
    elif isinstance(x, dict):
        for k, v in x.items():
            _walk(k, nums, strs)
            _walk(v, nums, strs)
    elif isinstance(x, list | tuple):
        for v in x:
            _walk(v, nums, strs)


def _decimals(tok: str) -> int:
    return len(tok.split(".")[1]) if "." in tok else 0


def check(
    answer: str, tool_results: list[Any], question: str = "", player_names: set[str] | None = None
) -> Report:
    nums: list[float] = []
    strs: list[str] = []
    for r in tool_results:
        _walk(r, nums, strs)
    _walk(question, nums, strs)
    known = sorted(set(nums))
    blob = json.dumps(tool_results, default=str) + " " + question
    seasons = {m.group(0).replace("\u2013", "-") for m in SEASON.finditer(blob)}

    bad: list[str] = []
    checked = 0
    text_wo_seasons = LABELS.sub(" ", answer)
    known_set = set(known)
    for m in SEASON.finditer(answer):
        label = m.group(0).replace("\u2013", "-")
        start = int(label[:4])
        # "2027-28" is grounded if the label appears, or if season id 2027 does (tools return
        # season ids; the GM writes them as labels) and the suffix is the following year
        derived = float(start) in known_set and int(label[5:]) == (start + 1) % 100
        if label not in seasons and not derived:
            bad.append(m.group(0))
        text_wo_seasons = text_wo_seasons.replace(m.group(0), " ")
    for m in NUM.finditer(text_wo_seasons):
        tok = m.group("n").replace(",", "")
        x = float(tok)
        if m.group("neg"):
            x = -x
        unit = (m.group("unit") or "").lower()
        scale = SCALE.get(unit, 1.0)  # fmt: skip
        tol = 0.5 * 10 ** (-_decimals(tok))
        checked += 1
        cands = [x * scale] if scale != 1.0 else [x]
        ok = False
        for v in known:
            for c in cands:
                if unit == "%":
                    hit = abs(v * 100 - x) <= tol + 1e-9 or abs(v - x) <= tol + 1e-9
                elif scale != 1.0:  # sign may be carried by words ("loses $6.15M")
                    t_ = tol * scale + 1e-6
                    hit = abs(v - c) <= t_ or abs(abs(v) - abs(c)) <= t_
                else:
                    t = tol + 1e-9
                    hit = (abs(v - x) <= t or abs(v / 1e6 - x) <= t or abs(v * 100 - x) <= t
                           or abs(abs(v) - abs(x)) <= t)  # fmt: skip
                if hit:
                    ok = True
                    break
            if ok:
                break
        if not ok and scale == 1.0 and unit == "" and x.is_integer() and 0 <= x <= 10:
            ok = True  # small counts in prose ("two players", "top 5") aren't data claims
        if not ok:
            bad.append(m.group(0).strip())

    names_bad: list[str] = []
    if player_names:
        joined = " ".join(strs)
        for m in CAPS.finditer(answer):
            phrase = m.group(0)
            words = phrase.split()
            # any 2-4 word window that is a known player's full name
            for i in range(len(words)):
                for j in range(i + 2, min(len(words), i + 4) + 1):
                    cand = " ".join(words[i:j]).rstrip(".,;:'\u2019s")
                    if cand in player_names and cand not in joined and cand not in names_bad:
                        names_bad.append(cand)
    return Report(not bad and not names_bad, checked, bad, names_bad)
