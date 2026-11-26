"""Season identifiers. ``season_id`` is the year a season starts: 2025 is the 2025-26 season."""

from __future__ import annotations

import re

SEASON_TYPES = {"regular": "Regular Season", "playoffs": "Playoffs", "playin": "PlayIn"}
PLAYIN_FIRST_SEASON = 2020  # the play-in tournament started in 2020-21
_LABEL = re.compile(r"^(\d{4})-(\d{2})$")


def season_label(season_id: int) -> str:
    return f"{season_id}-{(season_id + 1) % 100:02d}"


def season_id_from_label(label: str) -> int:
    m = _LABEL.match(label)
    if not m:
        raise ValueError(f"bad season label {label!r}; expected e.g. '2025-26'")
    start, end = int(m.group(1)), int(m.group(2))
    if (start + 1) % 100 != end:
        raise ValueError(f"bad season label {label!r}: years are not consecutive")
    return start


def season_range(first: int, last: int) -> list[int]:
    if first > last:
        raise ValueError("first season is after last season")
    return list(range(first, last + 1))
