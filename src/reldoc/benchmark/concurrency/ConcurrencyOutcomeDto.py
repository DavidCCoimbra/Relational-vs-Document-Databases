from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.benchmark.concurrency.ConcurrencyResult import ConcurrencyResult


@dataclass(frozen=True, slots=True)
class ConcurrencyOutcomeDto:
    results: list[ConcurrencyResult]
    report_path: Path
