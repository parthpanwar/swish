from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def request_fingerprint(source: str, endpoint: str, params: dict[str, Any]) -> str:
    """Stable identity of a request: same source, endpoint and params -> same fingerprint."""
    payload = canonical_json({"source": source, "endpoint": endpoint.lower(), "params": params})
    return hashlib.sha256(payload.encode()).hexdigest()


def _structure(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _structure(v) for k, v in sorted(obj.items())}
    if isinstance(obj, list):
        # A list's structure is the set of its distinct element structures, so row counts and
        # values never change the hash, but an added or removed key anywhere does.
        return sorted({canonical_json(_structure(v)) for v in obj})
    # Scalars (including null) are all equivalent: a column that is all-null in one season and
    # numeric in another is not drift.
    return "scalar"


def schema_hash(obj: Any) -> str:
    """Hash of a JSON document's key structure, ignoring values (used to detect schema drift)."""
    return hashlib.sha256(canonical_json(_structure(obj)).encode()).hexdigest()
