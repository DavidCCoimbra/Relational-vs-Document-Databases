from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from sqlalchemy import func, insert, select, text
from sqlalchemy.schema import CreateTable

from reldoc.framework.core.config.enums.Target import Target
from reldoc.ingestion.batch.BatchLoaderBase import BatchLoaderBase
from reldoc.ingestion.mysql.enums.BulkLoad import BulkLoad
from reldoc.ingestion.mysql.MySQLLoadPlan import MySQLLoadPlan
from reldoc.ingestion.mysql.MySQLSchema import MySQLSchema

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from sqlalchemy import TextClause
    from sqlalchemy.engine import Engine

    from reldoc.framework.etl.batches.dtos.TablePlanDto import Row, TablePlanDto
    from reldoc.framework.etl.contracts.ILoadObserver import ILoadObserver
    from reldoc.framework.etl.contracts.TableSet import TableSet


class MySQLLoader(BatchLoaderBase):
    CHECKS_OFF: ClassVar[TextClause] = text("SET SESSION foreign_key_checks = 0, unique_checks = 0")
    CHECKS_ON: ClassVar[TextClause] = text("SET SESSION foreign_key_checks = 1, unique_checks = 1")

    def __init__(
        self,
        engine: Engine,
        *,
        batch_size: int,
        workers: int,
        bulk: BulkLoad = BulkLoad.NONE,
        observer: ILoadObserver | None = None,
    ) -> None:
        super().__init__(batch_size=batch_size, workers=workers, observer=observer)
        self._engine = engine
        self._bulk = bulk

    @property
    @override
    def target(self) -> Target:
        return Target.MYSQL

    @override
    def load(self) -> Mapping[str, int]:
        written = super().load()
        if self._bulk is BulkLoad.CONSTRAINTS_AFTER:
            with self._engine.begin() as connection:
                for statement in MySQLSchema.foreign_key_statements(connection.dialect):
                    connection.execute(text(statement))
        return written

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
        if self._bulk is not BulkLoad.CONSTRAINTS_AFTER:
            MySQLSchema.metadata.create_all(self._engine)
            return
        with self._engine.begin() as connection:
            for table in MySQLSchema.tables():
                connection.execute(CreateTable(table, include_foreign_key_constraints=[]))

    @override
    def _plan(self, tables: TableSet) -> list[list[TablePlanDto]]:
        return MySQLLoadPlan.levels(tables)

    @override
    def _write(self, name: str, batch: Sequence[Row]) -> None:
        with self._engine.begin() as connection:
            if self._bulk is BulkLoad.NONE:
                connection.execute(insert(MySQLSchema.table(name)), list(batch))
                return
            # Session variables stay with the pooled connection, so they are always put back.
            connection.execute(self.CHECKS_OFF)
            try:
                connection.execute(insert(MySQLSchema.table(name)), list(batch))
            finally:
                connection.execute(self.CHECKS_ON)
