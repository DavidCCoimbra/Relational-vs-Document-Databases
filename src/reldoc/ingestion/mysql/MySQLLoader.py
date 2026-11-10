from __future__ import annotations

from typing import TYPE_CHECKING, override

from sqlalchemy import func, insert, select, text

from reldoc.framework.core.config.enums.Target import Target
from reldoc.ingestion.batch.BatchLoaderBase import BatchLoaderBase
from reldoc.ingestion.mysql.MySQLLoadPlan import MySQLLoadPlan
from reldoc.ingestion.mysql.MySQLSchema import MySQLSchema

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from sqlalchemy.engine import Engine

    from reldoc.framework.etl.batches.dtos.TablePlanDto import Row, TablePlanDto
    from reldoc.framework.etl.contracts.TableSet import TableSet


class MySQLLoader(BatchLoaderBase):
    def __init__(self, engine: Engine, *, batch_size: int, workers: int) -> None:
        super().__init__(batch_size=batch_size, workers=workers)
        self._engine = engine

    @property
    @override
    def target(self) -> Target:
        return Target.MYSQL

    @override
    def _refresh_statistics(self) -> None:
        with self._engine.connect() as connection:
            for table in MySQLSchema.tables():
                connection.execute(text(f"ANALYZE TABLE {table.name}")).all()

    @override
    def count(self) -> Mapping[str, int]:
        with self._engine.connect() as connection:
            return {
                table.name: connection.execute(select(func.count()).select_from(table)).scalar_one()
                for table in MySQLSchema.tables()
            }

    @override
    def _create_schema(self) -> None:
        MySQLSchema.metadata.drop_all(self._engine)
        MySQLSchema.metadata.create_all(self._engine)

    @override
    def _plan(self, tables: TableSet) -> list[list[TablePlanDto]]:
        return MySQLLoadPlan.levels(tables)

    @override
    def _write(self, name: str, batch: Sequence[Row]) -> None:
        with self._engine.begin() as connection:
            connection.execute(insert(MySQLSchema.table(name)), list(batch))
