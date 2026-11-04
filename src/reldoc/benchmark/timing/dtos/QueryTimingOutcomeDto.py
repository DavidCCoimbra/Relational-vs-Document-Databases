from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.benchmark.timing.dtos.TimingSummaryDto import TimingSummaryDto


@dataclass(frozen=True, slots=True)
class QueryTimingOutcomeDto:
    summaries: list[TimingSummaryDto]
    report_path: Path
