from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.benchmark.ingestion.IngestionSampleDto import IngestionSampleDto
    from reldoc.benchmark.ingestion.ModeSummaryDto import ModeSummaryDto


@dataclass(frozen=True, slots=True)
class IngestionOutcomeDto:
    samples: list[IngestionSampleDto]
    summary: list[ModeSummaryDto]
    report_path: Path
