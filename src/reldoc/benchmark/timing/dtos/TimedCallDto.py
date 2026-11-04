from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.framework.core.config.enums.Target import Target


@dataclass(frozen=True, slots=True)
class TimedCallDto:
    target: Target
    operation: str
    run: int
    measured: bool
    elapsed_ms: float
    database_cpu_ms: float | None = None
    rows: int | None = None
    rows_read: int | None = None
