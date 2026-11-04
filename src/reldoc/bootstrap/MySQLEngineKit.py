from typing import Any, override

from sqlalchemy.engine import Engine

from reldoc.bootstrap.abstracts.EngineKitBase import EngineKitBase, Plans
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.etl.contracts.ILoader import ILoader
from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection
from reldoc.framework.infrastructure.servers.MySQLServerState import MySQLServerState
from reldoc.ingestion.mysql.enums.BulkLoad import BulkLoad
from reldoc.ingestion.mysql.MySQLLoader import MySQLLoader
from reldoc.tuning.average.contracts.IStoredAverage import IStoredAverage
from reldoc.tuning.average.MySQLStoredAverage import MySQLStoredAverage
from reldoc.tuning.indexes.contracts.IIndexManager import IIndexManager
from reldoc.tuning.indexes.MySQLIndexManager import MySQLIndexManager
from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
from reldoc.tuning.plans.MySQLPlanCapture import MySQLPlanCapture
from reldoc.workload.contracts.IProbedStore import IProbedStore
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto
from reldoc.workload.mysql.MySQLMovieStore import MySQLMovieStore


class MySQLEngineKit(EngineKitBase):
    target = Target.MYSQL

    def __init__(self, settings: Settings, *, pool_size: int) -> None:
        super().__init__(settings, pool_size=pool_size)
        self._connection = MySQLConnection(settings.mysql, pool_size=pool_size)

    @property
    def engine(self) -> Engine:
        return self._connection.open()

    @override
    def _new_store(self, improvements: StoreImprovementsDto) -> IProbedStore:
        engine, read_engine = self._store_engines(self._pool_size)
        return MySQLMovieStore(engine, read_engine, improvements)

    def _store_engines(self, pool_size: int) -> tuple[Engine, Engine]:
        settings = self._settings.mysql
        return (
            MySQLConnection(settings, pool_size=pool_size, explicit_transactions=True).open(),
            MySQLConnection(settings, pool_size=pool_size, autocommit=True).open(),
        )

    @override
    def _close_connections(self) -> None:
        self._connection.close()

    @override
    def index_manager(self) -> IIndexManager:
        return MySQLIndexManager(self.engine)

    @override
    def stored_average(self) -> IStoredAverage:
        return MySQLStoredAverage(self.engine)

    @override
    def loader(self, *, batch_size: int, workers: int, bulk: BulkLoad = BulkLoad.NONE) -> ILoader:
        return MySQLLoader(self.engine, batch_size=batch_size, workers=workers, bulk=bulk)

    @override
    def plans(self, inputs: PlanInputsDto, improvements: StoreImprovementsDto | None) -> Plans:
        engine, read_engine = self._store_engines(1)
        store = MySQLMovieStore(engine, read_engine, improvements)
        try:
            return MySQLPlanCapture(read_engine, self.engine).capture(store, inputs)
        finally:
            store.close()

    @override
    def hostname(self) -> str:
        return MySQLServerState(self.engine).hostname()

    @override
    def rows_read(self) -> int:
        return MySQLServerState(self.engine).rows_read()

    @override
    def server_state(self) -> dict[str, Any]:
        return MySQLServerState(self.engine).read()
