from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


@dataclass(frozen=True, slots=True)
class StoredTableDto:
    """A written file, with the evidence that goes into the manifest."""

    name: str
    path: Path
    rows: int
    sha256: str
