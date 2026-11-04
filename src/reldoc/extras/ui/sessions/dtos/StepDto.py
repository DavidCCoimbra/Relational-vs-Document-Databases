from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StepDto:
    name: str
    status: str
    seconds: int | None
