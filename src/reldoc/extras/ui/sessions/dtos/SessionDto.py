from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime
    from pathlib import Path


@dataclass(frozen=True, slots=True)
class SessionDto:
    name: str
    started: datetime
    level: str
    monitoring: bool
    code_version: str
    finished: bool
    folder: Path
