from typing import override

from sqlalchemy.engine import Engine

from reldoc.bootstrap.EngineKitBase import EngineKitBase, Plans
from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.core.config.Target import Target
from reldoc.framework.etl.contracts.ILoader import ILoader
from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection
from reldoc.ingestion.mysql.BulkLoad import BulkLoad
from reldoc.ingestion.mysql.MySQLLoader import MySQLLoader
from reldoc.tuning.average.IStoredAverage import IStoredAverage
from reldoc.tuning.average.MySQLStoredAverage import MySQLStoredAverage
from reldoc.tuning.indexes.IIndexManager import IIndexManager
from reldoc.tuning.indexes.MySQLIndexManager import MySQLIndexManager
from reldoc.tuning.plans.MySQLPlanCapture import MySQLPlanCapture
from reldoc.tuning.plans.PlanInputsDto import PlanInputsDto
from reldoc.workload.contracts.IProbedStore import IProbedStore
from reldoc.workload.improvements.StoreImprovements import StoreImprovements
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
    def _new_store(self, improvements: StoreImprovements) -> IProbedStore:
        settings, pool_size = self._settings.mysql, self._pool_size
        return MySQLMovieStore(
            MySQLConnection(settings, pool_size=pool_size, explicit_transactions=True).open(),
            MySQLConnection(settings, pool_size=pool_size, autocommit=True).open(),
            improvements,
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
    def plans(self, inputs: PlanInputsDto, improvements: StoreImprovements | None) -> Plans:
        return MySQLPlanCapture(self._settings).capture(inputs, improvements)
