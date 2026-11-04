from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.framework.core.config.Target import Target


@dataclass(frozen=True, slots=True)
class AnalyticsSummaryDto:
    target: Target
    runs: int
    p50_ms: float
    p95_ms: float
    p99_ms: float
    min_ms: float
    max_ms: float
    database_cpu_ms: float | None
