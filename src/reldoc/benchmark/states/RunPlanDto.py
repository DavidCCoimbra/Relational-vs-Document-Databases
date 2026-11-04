from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence


@dataclass(frozen=True, slots=True)
class RunPlanDto:
    clients: Sequence[int]
    blocks: int
    duration_s: float
    warmup_s: float
    pause_s: float
    read_share: float
    catalog_writes: int
