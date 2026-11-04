from typing import Any, override

from pymongo import MongoClient
from pymongo.database import Database

from reldoc.bootstrap.abstracts.EngineKitBase import EngineKitBase, Plans
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.etl.contracts.ILoader import ILoader
from reldoc.framework.infrastructure.connections.MongoConnection import (
    MongoConnection,
    MongoDocument,
)
from reldoc.framework.infrastructure.servers.MongoServerState import MongoServerState
from reldoc.ingestion.mongo.MongoLoader import MongoLoader
from reldoc.ingestion.mysql.enums.BulkLoad import BulkLoad
from reldoc.tuning.average.contracts.IStoredAverage import IStoredAverage
from reldoc.tuning.average.MongoStoredAverage import MongoStoredAverage
from reldoc.tuning.indexes.contracts.IIndexManager import IIndexManager
from reldoc.tuning.indexes.MongoIndexManager import MongoIndexManager
from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
from reldoc.tuning.plans.MongoCommandListener import MongoCommandListener
from reldoc.tuning.plans.MongoPlanCapture import MongoPlanCapture
from reldoc.workload.contracts.IProbedStore import IProbedStore
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto
from reldoc.workload.mongo.MongoMovieStore import MongoMovieStore


class MongoEngineKit(EngineKitBase):
    target = Target.MONGO

    def __init__(self, settings: Settings, *, pool_size: int) -> None:
        super().__init__(settings, pool_size=pool_size)
        self._connection = MongoConnection(settings.mongo, pool_size=pool_size)

    @property
    def client(self) -> MongoClient[MongoDocument]:
        return self._connection.open()

    @property
    def database(self) -> Database[MongoDocument]:
        return self.client[self._settings.mongo.database]

    @override
    def _new_store(self, improvements: StoreImprovementsDto) -> IProbedStore:
        client = MongoConnection(self._settings.mongo, pool_size=self._pool_size).open()
        return MongoMovieStore(client, self._settings.mongo.database, improvements)

    @override
    def _close_connections(self) -> None:
        self._connection.close()

    @override
    def index_manager(self) -> IIndexManager:
        return MongoIndexManager(self.database)

    @override
    def stored_average(self) -> IStoredAverage:
        return MongoStoredAverage(self.database)

    @override
    def loader(self, *, batch_size: int, workers: int, bulk: BulkLoad = BulkLoad.NONE) -> ILoader:
        if bulk is not BulkLoad.NONE:
            msg = f"MongoDB has no bulk-load variant: {bulk}"
            raise ValueError(msg)
        return MongoLoader(self.database, batch_size=batch_size, workers=workers)

    @override
    def plans(self, inputs: PlanInputsDto, improvements: StoreImprovementsDto | None) -> Plans:
        listener = MongoCommandListener()
        client = MongoConnection(self._settings.mongo, pool_size=1, listeners=[listener]).open()
        store = MongoMovieStore(client, self._settings.mongo.database, improvements)
        try:
            return MongoPlanCapture(listener, self.database).capture(store, inputs)
        finally:
            store.close()

    @override
    def hostname(self) -> str:
        return MongoServerState(self.client).hostname()

    @override
    def rows_read(self) -> int:
        return MongoServerState(self.client).rows_read()

    @override
    def server_state(self) -> dict[str, Any]:
        return MongoServerState(self.client).read()
