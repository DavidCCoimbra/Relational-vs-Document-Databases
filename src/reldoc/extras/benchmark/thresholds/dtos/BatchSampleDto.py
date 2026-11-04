from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.framework.core.config.enums.Target import Target


@dataclass(frozen=True, slots=True)
class BatchSampleDto:
    round_index: int
    batch_size: int
    workers: int
    target: Target
    position: int
    elapsed_ns: int
