from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.framework.core.config.enums.Target import Target


@dataclass(frozen=True, slots=True)
class StorageOutcomeDto:
    sizes: dict[Target, dict[str, int]]
    report_path: Path
