from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class VerifyCheckDto:
    name: str
    passed: bool
    detail: str
