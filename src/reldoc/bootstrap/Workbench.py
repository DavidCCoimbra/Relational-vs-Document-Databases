from collections.abc import Collection
from dataclasses import asdict
from typing import Any, ClassVar, Self

from reldoc.bootstrap.abstracts.EngineKitBase import EngineKitBase
from reldoc.bootstrap.MongoEngineKit import MongoEngineKit
from reldoc.bootstrap.MySQLEngineKit import MySQLEngineKit
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.infrastructure.connections.dtos.DatabasesDto import DatabasesDto
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog
from reldoc.tuning.plans.PlanInputsFinder import PlanInputsFinder
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto


class Workbench:
    UNKNOWN_TARGET: ClassVar[str] = "unknown target: {}"

    def __init__(self, settings: Settings, *, min_pool_size: int = 0) -> None:
        self.settings = settings
        pool_size = max(settings.app.pool_size, min_pool_size)
        self.mysql = MySQLEngineKit(settings, pool_size=pool_size)
        self.mongo = MongoEngineKit(settings, pool_size=pool_size)
        self.kits: tuple[EngineKitBase, ...] = (self.mysql, self.mongo)

    def kit(self, target: Target) -> EngineKitBase:
        match target:
            case Target.MYSQL:
                return self.mysql
            case Target.MONGO:
                return self.mongo
            case _:
                raise ValueError(self.UNKNOWN_TARGET.format(target))

    def databases(self) -> DatabasesDto:
        return DatabasesDto(self.mysql.engine, self.mongo.database)

    def capture_plans(self, improvements: StoreImprovementsDto | None = None) -> dict[str, Any]:
        inputs = PlanInputsFinder.busiest(self.settings)
        return {
            "inputs": asdict(inputs),
            **{kit.target: kit.plans(inputs, improvements) for kit in self.kits},
        }

    def set_optimized(self, *, on: bool, groups: Collection[int] = IndexCatalog.KEPT) -> None:
        for kit in self.kits:
            average = kit.stored_average()
            if on:
                kit.index_manager().set_groups(groups)
                average.apply()
            else:
                average.remove()
                kit.index_manager().set_groups(())

    def close(self) -> None:
        for kit in self.kits:
            kit.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()
