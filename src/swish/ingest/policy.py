"""Per-source access policy, read from the terms-review record in ``docs/sources/<key>.md``.

The front matter is the single place where a human records that a source's terms were reviewed.
Adapters refuse to run unless ``status: approved``.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel

from swish.ingest.errors import SourceNotApprovedError

Status = Literal["approved", "rejected", "pending_review"]


class SourcePolicy(BaseModel):
    source_key: str
    status: Status
    reviewed_by: str | None = None
    reviewed_on: date | None = None
    terms_url: str | None = None
    allowed_to_cache_raw: bool = False
    allowed_for_tool_use: bool = False
    min_interval_seconds: float = 3.0
    jitter_seconds: float = 0.5
    max_concurrency: int = 1
    timeout_seconds: float = 30.0

    def require_approved(self) -> None:
        if self.status != "approved":
            raise SourceNotApprovedError(
                f"source '{self.source_key}' has status '{self.status}'. Review its terms and set "
                f"status: approved in docs/sources/{self.source_key}.md before ingesting."
            )


def load_policy(source_key: str, sources_dir: Path) -> SourcePolicy:
    path = Path(sources_dir) / f"{source_key}.md"
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValueError(f"{path} has no YAML front matter")
    _, front, _ = text.split("---", 2)
    data = yaml.safe_load(front) or {}
    policy = SourcePolicy.model_validate(data)
    if policy.source_key != source_key:
        raise ValueError(f"{path} declares source_key={policy.source_key!r}")
    return policy
