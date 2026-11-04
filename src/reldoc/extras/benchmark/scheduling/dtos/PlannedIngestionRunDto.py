from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.extras.benchmark.ingestion.IngestionTarget import IngestionTarget


@dataclass(frozen=True, slots=True)
class PlannedIngestionRunDto:
    block: int
    workers: int
    targets: tuple[IngestionTarget, ...]
    measured: bool
