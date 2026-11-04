from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.framework.core.config.Target import Target


@dataclass(frozen=True, slots=True)
class AnalyticsCallDto:
    target: Target
    index: int
    measured: bool
    elapsed_ms: float
    database_cpu_ms: float | None
    rows: int
