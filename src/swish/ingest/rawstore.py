"""Content-addressed, write-once store for raw source responses.

Layout: ``<root>/<source>/<endpoint>/<partition>/<sha[:2]>/<sha>.json.gz``. The SHA-256 is of the
uncompressed body, so identical responses are stored once and a payload can always be verified.
"""

from __future__ import annotations

import gzip
import hashlib
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

_SAFE = re.compile(r"[^A-Za-z0-9._=-]+")


def _safe(part: str) -> str:
    cleaned = _SAFE.sub("_", part).strip("._")
    if not cleaned:
        raise ValueError(f"unsafe path component: {part!r}")
    return cleaned


@dataclass(frozen=True)
class RawRef:
    sha256: str
    path: Path
    byte_size: int  # uncompressed


class RawStore:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def path_for(self, source: str, endpoint: str, partition: str, sha: str) -> Path:
        return (
            self.root
            / _safe(source)
            / _safe(endpoint)
            / _safe(partition)
            / sha[:2]
            / f"{sha}.json.gz"
        )

    def put(self, source: str, endpoint: str, partition: str, body: bytes) -> RawRef:
        sha = hashlib.sha256(body).hexdigest()
        path = self.path_for(source, endpoint, partition, sha)
        if path.exists():
            return RawRef(sha, path, len(body))
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
                gz.write(body)
            os.replace(tmp, path)  # atomic: readers never see a partial file
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
        return RawRef(sha, path, len(body))

    def get(self, ref_or_path: RawRef | Path, *, verify: bool = True) -> bytes:
        path = ref_or_path.path if isinstance(ref_or_path, RawRef) else Path(ref_or_path)
        body = gzip.decompress(path.read_bytes())
        if verify:
            expected = path.name.removesuffix(".json.gz")
            actual = hashlib.sha256(body).hexdigest()
            if actual != expected:
                raise ValueError(f"raw payload corrupted: {path} hashes to {actual}")
        return body
