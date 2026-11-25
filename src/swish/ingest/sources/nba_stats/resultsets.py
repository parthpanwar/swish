"""Parse NBA Stats JSON into DataFrames.

Handles the three shapes the API returns:
1. ``{"resultSets": [{"name", "headers": [..], "rowSet": [[..]]}]}``  (most endpoints)
2. ``{"resultSet": {...}}``  (single result set)
3. ``{"resultSets": {"name", "headers": [{columnNames, columnSpan, columnsToSkip}, ...],
   "rowSet"}}``  (grouped headers, e.g. shot locations by zone)
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from swish.ingest.errors import SchemaDriftError


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _flatten_grouped_headers(headers: list[dict[str, Any]]) -> list[str]:
    """Combine a grouping header row (e.g. shot zones) with the column-name row."""
    if len(headers) != 2:
        raise SchemaDriftError(f"expected 2 grouped header rows, got {len(headers)}")
    group, cols = headers
    names: list[str] = list(cols["columnNames"])
    skip = int(group.get("columnsToSkip", 0))
    span = int(group.get("columnSpan", 1))
    groups: list[str] = list(group["columnNames"])
    if skip + span * len(groups) != len(names):
        raise SchemaDriftError("grouped header spans do not match the column count")
    out = names[:skip]
    for gi, gname in enumerate(groups):
        for ci in range(span):
            out.append(f"{_slug(gname)}__{names[skip + gi * span + ci]}")
    return out


def _frame(name: str, headers: Any, rows: list[list[Any]]) -> tuple[str, pd.DataFrame]:
    if headers and isinstance(headers[0], dict):
        columns = _flatten_grouped_headers(headers)
    else:
        columns = list(headers)
    if len(set(columns)) != len(columns):
        raise SchemaDriftError(f"duplicate column names in result set {name!r}")
    if rows and any(len(r) != len(columns) for r in rows):
        raise SchemaDriftError(f"row width does not match headers in result set {name!r}")
    return name, pd.DataFrame(rows, columns=columns)


def parse_result_sets(doc: dict[str, Any]) -> dict[str, pd.DataFrame]:
    if "resultSets" in doc:
        sets = doc["resultSets"]
    elif "resultSet" in doc:
        sets = doc["resultSet"]
    else:
        raise SchemaDriftError(f"no resultSets in response; top-level keys: {sorted(doc)}")
    if isinstance(sets, dict):
        sets = [sets]
    out: dict[str, pd.DataFrame] = {}
    for rs in sets:
        try:
            name, df = _frame(rs["name"], rs["headers"], rs["rowSet"])
        except KeyError as exc:
            raise SchemaDriftError(f"result set missing key {exc}") from exc
        out[name] = df
    return out


def require_columns(df: pd.DataFrame, required: set[str], where: str) -> None:
    missing = required - set(df.columns)
    if missing:
        raise SchemaDriftError(f"{where}: missing columns {sorted(missing)}")
