from __future__ import annotations

from enum import StrEnum


class Severity(StrEnum):
    ERROR = "error"
    """Stops the pipeline."""
    WARNING = "warning"
    """Recorded in the manifest, but the pipeline continues."""
