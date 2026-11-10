from __future__ import annotations

from dataclasses import dataclass

from reldoc.framework.core.config.enums.Target import Target


@dataclass(frozen=True, slots=True)
class IngestionTargetDto:
    target: Target

    @property
    def name(self) -> str:
        return self.target.value

    @classmethod
    def databases(cls) -> tuple[IngestionTargetDto, ...]:
        return tuple(cls(target) for target in Target.all())
