from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class ProbedCallDto:
    target: str
    elapsed_ms: float | None
    result: Any
    sent: list[str] = field(default_factory=list[str])
    plans: list[str] = field(default_factory=list[str])
    error: str | None = None
