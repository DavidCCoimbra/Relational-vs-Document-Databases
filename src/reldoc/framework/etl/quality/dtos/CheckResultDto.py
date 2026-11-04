from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CheckResultDto:
    check: str
    passed: bool
    detail: str
