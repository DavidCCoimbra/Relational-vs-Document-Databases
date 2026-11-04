from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


@dataclass(frozen=True, slots=True)
class IndexBuildOutcomeDto:
    seconds_by_target: dict[str, dict[str, float]]
    report_path: Path
