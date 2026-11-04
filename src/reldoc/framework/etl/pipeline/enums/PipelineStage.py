from __future__ import annotations

from enum import StrEnum


class PipelineStage(StrEnum):
    TRANSFORM = "transform"
    """Extract + transform + gates + Parquet write."""
    LOAD = "load"
    """Load of the Parquet into every target."""

    @classmethod
    def all(cls) -> tuple[PipelineStage, ...]:
        """Every stage, in the order they run."""
        return tuple(cls)
