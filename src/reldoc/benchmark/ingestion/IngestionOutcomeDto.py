from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.benchmark.ingestion.IngestionReport import IngestionReport


@dataclass(frozen=True, slots=True)
class IngestionOutcomeDto:
    report: IngestionReport
    report_path: Path
