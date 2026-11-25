from pathlib import Path

import pytest

from swish.ingest.errors import BlockedError, SourceNotApprovedError
from swish.ingest.framework import IngestionContext, InMemoryRunRecorder
from swish.ingest.policy import SourcePolicy, load_policy
from swish.ingest.rawstore import RawStore
from swish.ingest.transport import RequestSpec, TransportResponse
from tests.fakes import FakeClock, ScriptedTransport, ok

REPO = Path(__file__).resolve().parents[3]


def write_policy(tmp_path: Path, body: str) -> Path:
    (tmp_path / "nba_stats.md").write_text(f"---\n{body}\n---\n# notes\n")
    return tmp_path


def test_load_policy_reads_front_matter(tmp_path: Path) -> None:
    d = write_policy(tmp_path, "source_key: nba_stats\nstatus: approved\nmin_interval_seconds: 2.5")
    p = load_policy("nba_stats", d)
    assert p.status == "approved" and p.min_interval_seconds == 2.5


def test_policy_key_mismatch_rejected(tmp_path: Path) -> None:
    d = write_policy(tmp_path, "source_key: other\nstatus: approved")
    with pytest.raises(ValueError):
        load_policy("nba_stats", d)


def test_every_repo_source_record_parses() -> None:
    files = sorted((REPO / "docs" / "sources").glob("*.md"))
    assert files
    for f in files:
        load_policy(f.stem, f.parent)


def build(policy: SourcePolicy, transport: ScriptedTransport, raw: Path) -> IngestionContext:
    clock = FakeClock()
    return IngestionContext.build(
        policy, transport, RawStore(raw), InMemoryRunRecorder(), sleep=clock.sleep, clock=clock
    )


def test_unapproved_source_refuses_to_run(raw_root: Path) -> None:
    policy = SourcePolicy(source_key="nba_stats", status="pending_review")
    with pytest.raises(SourceNotApprovedError):
        build(policy, ScriptedTransport(ok({})), raw_root)


def test_run_records_payload_and_success(approved_policy: SourcePolicy, raw_root: Path) -> None:
    ctx = build(approved_policy, ScriptedTransport(ok({"resultSets": []})), raw_root)
    with ctx.run("job", "p") as h:
        payload = h.fetch(RequestSpec("e", {"a": 1}, partition="p"))
        h.add_rows(3)
    rec = ctx.recorder
    assert isinstance(rec, InMemoryRunRecorder)
    assert rec.runs[1]["status"] == "success" and rec.runs[1]["n_requests"] == 1
    assert rec.runs[1]["n_rows"] == 3
    assert payload.raw_ref is not None and payload.raw_ref.path.exists()


def test_blocked_run_is_recorded_as_blocked(approved_policy: SourcePolicy, raw_root: Path) -> None:
    ctx = build(approved_policy, ScriptedTransport(TransportResponse(403, b"", None)), raw_root)
    with pytest.raises(BlockedError), ctx.run("job") as h:
        h.fetch(RequestSpec("e"))
    assert isinstance(ctx.recorder, InMemoryRunRecorder)
    assert ctx.recorder.runs[1]["status"] == "blocked"


def test_raw_not_cached_when_policy_forbids(raw_root: Path) -> None:
    policy = SourcePolicy(source_key="nba_stats", status="approved", allowed_to_cache_raw=False)
    ctx = build(policy, ScriptedTransport(ok({})), raw_root)
    payload = ctx.fetch(RequestSpec("e"))
    assert payload.raw_ref is None
    assert not raw_root.exists()
