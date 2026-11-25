from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Severity = Literal["block", "flag"]


@dataclass(frozen=True)
class Issue:
    severity: Severity
    where: str  # e.g. "2025.salary_cap" or "contract abc, row 4"
    message: str

    def __str__(self) -> str:
        return f"[{self.severity}] {self.where}: {self.message}"


def is_url(value: str | None) -> bool:
    return bool(value) and str(value).startswith(("https://", "http://"))


def blocking(issues: list[Issue]) -> list[Issue]:
    return [i for i in issues if i.severity == "block"]
