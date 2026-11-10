from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.extras.benchmark.batches.dtos.BatchSampleDto import BatchSampleDto


@dataclass(frozen=True, slots=True)
class BatchSizeOutcomeDto:
    samples: list[BatchSampleDto]
    medians_s: dict[str, dict[int, float]]
    best: dict[str, int]
    report_path: Path
