from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.framework.core.config.enums.Target import Target


@dataclass(frozen=True, slots=True)
class SettleRoundDto:
    target: Target
    choice: str
    operations_per_s: float
    database_cpu_cores: float | None
