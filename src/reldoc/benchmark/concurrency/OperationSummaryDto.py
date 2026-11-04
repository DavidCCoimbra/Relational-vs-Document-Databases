from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class OperationSummaryDto:
    kind: str
    count: int
    p50_ms: float
    p95_ms: float
    p99_ms: float
