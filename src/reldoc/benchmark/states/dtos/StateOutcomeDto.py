from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.benchmark.states.dtos.StateSummaryDto import StateSummaryDto


@dataclass(frozen=True, slots=True)
class StateOutcomeDto:
    summary: list[StateSummaryDto]
    report_path: Path
    consistent: bool
