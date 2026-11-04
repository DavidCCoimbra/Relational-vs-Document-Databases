from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.benchmark.concurrency.dtos.ConcurrencyResultDto import ConcurrencyResultDto


@dataclass(frozen=True, slots=True)
class ConcurrencyOutcomeDto:
    results: list[ConcurrencyResultDto]
    report_path: Path
