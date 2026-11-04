from __future__ import annotations

from dataclasses import dataclass

from reldoc.framework.core.config.enums.Target import Target
from reldoc.ingestion.mysql.enums.BulkLoad import BulkLoad


@dataclass(frozen=True, slots=True)
class IngestionTargetDto:
    target: Target
    bulk: BulkLoad = BulkLoad.NONE

    @property
    def name(self) -> str:
        return self.target.value if self.bulk is BulkLoad.NONE else f"{self.target}-{self.bulk}"

    @classmethod
    def databases(cls) -> tuple[IngestionTargetDto, ...]:
        return tuple(cls(target) for target in Target.all())

    @classmethod
    def bulk_experiment(cls) -> tuple[IngestionTargetDto, ...]:
        return tuple(cls(Target.MYSQL, bulk) for bulk in BulkLoad)
