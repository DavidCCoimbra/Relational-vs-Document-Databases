from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.framework.core.config.enums.Target import Target
from reldoc.ingestion.batch.BatchLoaderBase import BatchLoaderBase
from reldoc.ingestion.mongo.MongoLoadPlan import MongoLoadPlan

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from pymongo.database import Database

    from reldoc.framework.etl.batches.dtos.TablePlanDto import Row, TablePlanDto
    from reldoc.framework.etl.contracts.ILoadObserver import ILoadObserver
    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument


class MongoLoader(BatchLoaderBase):
    def __init__(
        self,
        database: Database[MongoDocument],
        *,
        batch_size: int,
        workers: int,
        observer: ILoadObserver | None = None,
    ) -> None:
        super().__init__(batch_size=batch_size, workers=workers, observer=observer)
        self._database = database

    @property
    @override
    def target(self) -> Target:
        return Target.MONGO

    @override
    def count(self) -> Mapping[str, int]:
        return {name: self._database[name].count_documents({}) for name in MongoLoadPlan.SCHEMAS}

    @override
    def _refresh_statistics(self) -> None:
        for name in MongoLoadPlan.SCHEMAS:
            self._database.command("planCacheClear", name)

    @override
    def _create_schema(self) -> None:
        for name, schema in MongoLoadPlan.SCHEMAS.items():
            self._database.drop_collection(name)
            self._database.create_collection(
                name,
                validator={"$jsonSchema": schema},
                validationLevel="strict",
                validationAction="error",
            )

    @override
    def _plan(self, tables: TableSet) -> list[list[TablePlanDto]]:
        return MongoLoadPlan.levels(tables)

    @override
    def _write(self, name: str, batch: Sequence[Row]) -> None:
        self._database[name].insert_many(list(batch))
