from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.benchmark.states.State import State
    from reldoc.framework.core.config.enums.Target import Target


@dataclass(frozen=True, slots=True)
class StateSummaryDto:
    state: State
    target: Target
    clients: int
    operations_per_s: float
    errors: int
    total_mismatches: int
    p50_ms: dict[str, float]
