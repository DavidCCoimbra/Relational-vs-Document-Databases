from typing import override

from pymongo import MongoClient
from pymongo.database import Database

from reldoc.bootstrap.EngineKitBase import EngineKitBase, Plans
from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.core.config.Target import Target
from reldoc.framework.etl.contracts.ILoader import ILoader
from reldoc.framework.infrastructure.connections.MongoConnection import (
    MongoConnection,
    MongoDocument,
)
from reldoc.ingestion.mongo.MongoLoader import MongoLoader
from reldoc.tuning.average.IStoredAverage import IStoredAverage
from reldoc.tuning.average.MongoStoredAverage import MongoStoredAverage
from reldoc.tuning.indexes.IIndexManager import IIndexManager
from reldoc.tuning.indexes.MongoIndexManager import MongoIndexManager
from reldoc.tuning.plans.MongoPlanCapture import MongoPlanCapture
from reldoc.tuning.plans.PlanInputsDto import PlanInputsDto
from reldoc.workload.contracts.IProbedStore import IProbedStore
from reldoc.workload.improvements.StoreImprovements import StoreImprovements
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
    def _new_store(self, improvements: StoreImprovements) -> IProbedStore:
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
    def loader(self, *, batch_size: int, workers: int) -> ILoader:
        return MongoLoader(self.database, batch_size=batch_size, workers=workers)

    @override
    def plans(self, inputs: PlanInputsDto, improvements: StoreImprovements | None) -> Plans:
        return MongoPlanCapture(self._settings).capture(inputs, improvements)
