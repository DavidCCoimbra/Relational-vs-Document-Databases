from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ModeSummaryDto:
    target: str
    workers: int
    runs: int
    min_s: float
    median_s: float
    max_s: float
    speedup: float
