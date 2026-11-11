from __future__ import annotations

from enum import StrEnum


class PipelineStage(StrEnum):
    TRANSFORM = "transform"
    LOAD = "load"

    @classmethod
    def all(cls) -> tuple[PipelineStage, ...]:
        return tuple(cls)
