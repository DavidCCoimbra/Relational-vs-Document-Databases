from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.extras.benchmark.concurrency.dtos.SettleRoundDto import SettleRoundDto


@dataclass(frozen=True, slots=True)
class SettleOutcomeDto:
    rounds: list[SettleRoundDto]
    report_path: Path
