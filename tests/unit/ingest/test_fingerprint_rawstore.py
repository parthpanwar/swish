from pathlib import Path

import pytest

from swish.ingest.fingerprint import request_fingerprint, schema_hash
from swish.ingest.rawstore import RawStore


def test_fingerprint_ignores_param_order_and_endpoint_case() -> None:
    a = request_fingerprint("nba_stats", "LeagueDash", {"Season": "2025-26", "PerMode": "Totals"})
    b = request_fingerprint("nba_stats", "leaguedash", {"PerMode": "Totals", "Season": "2025-26"})
    assert a == b
    assert a != request_fingerprint("nba_stats", "leaguedash", {"Season": "2024-25"})


def test_schema_hash_ignores_values_and_row_counts() -> None:
    a = {"resultSets": [{"headers": ["A", "B"], "rowSet": [[1, "x"], [2, None]]}]}
    b = {"resultSets": [{"headers": ["C", "D"], "rowSet": [[None, None]]}]}
    assert schema_hash(a) == schema_hash(b)


def test_schema_hash_detects_new_keys() -> None:
    a = {"resultSets": [{"headers": [], "rowSet": []}]}
    b = {"resultSets": [{"headers": [], "rowSet": [], "extra": 1}]}
    assert schema_hash(a) != schema_hash(b)


def test_rawstore_roundtrip_dedupes_and_verifies(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    ref1 = store.put("nba_stats", "leaguedashplayerstats", "2025_regular", b'{"a":1}')
    ref2 = store.put("nba_stats", "leaguedashplayerstats", "2025_regular", b'{"a":1}')
    assert ref1 == ref2
    assert store.get(ref1) == b'{"a":1}'
    assert len(list(tmp_path.rglob("*.json.gz"))) == 1
    assert not list(tmp_path.rglob("*.tmp"))


def test_rawstore_is_deterministic_bytes(tmp_path: Path) -> None:
    a = RawStore(tmp_path / "a").put("s", "e", "p", b"x" * 1000)
    b = RawStore(tmp_path / "b").put("s", "e", "p", b"x" * 1000)
    assert a.path.read_bytes() == b.path.read_bytes()


def test_rawstore_detects_corruption(tmp_path: Path) -> None:
    import gzip

    store = RawStore(tmp_path)
    ref = store.put("s", "e", "p", b"original")
    ref.path.write_bytes(gzip.compress(b"tampered"))
    with pytest.raises(ValueError, match="corrupted"):
        store.get(ref)


def test_rawstore_rejects_path_traversal(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    path = store.path_for("s", "../../etc", "p", "ab" * 32)
    assert tmp_path in path.parents
    with pytest.raises(ValueError):
        store.path_for("s", "..", "p", "ab" * 32)
