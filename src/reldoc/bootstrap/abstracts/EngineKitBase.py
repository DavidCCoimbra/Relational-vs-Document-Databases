from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any, ClassVar

from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.core.config.Settings import Settings
from reldoc.framework.etl.contracts.ILoader import ILoader
from reldoc.ingestion.mysql.enums.BulkLoad import BulkLoad
from reldoc.tuning.average.contracts.IStoredAverage import IStoredAverage
from reldoc.tuning.indexes.contracts.IIndexManager import IIndexManager
from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
from reldoc.workload.contracts.IProbedStore import IProbedStore
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

type Plans = Mapping[str, Sequence[object]]


class EngineKitBase(ABC):
    target: ClassVar[Target]

    def __init__(self, settings: Settings, *, pool_size: int) -> None:
        self._settings = settings
        self._pool_size = pool_size
        self._stores: list[IProbedStore] = []

    def store(self, improvements: StoreImprovementsDto | None = None) -> IProbedStore:
        store = self._new_store(improvements or StoreImprovementsDto())
        self._stores.append(store)
        return store

    def close(self) -> None:
        for store in self._stores:
            store.close()
        self._close_connections()

    @abstractmethod
    def _new_store(self, improvements: StoreImprovementsDto) -> IProbedStore: ...

    @abstractmethod
    def _close_connections(self) -> None: ...

    @abstractmethod
    def index_manager(self) -> IIndexManager: ...

    @abstractmethod
    def stored_average(self) -> IStoredAverage: ...

    @abstractmethod
    def loader(
        self, *, batch_size: int, workers: int, bulk: BulkLoad = BulkLoad.NONE
    ) -> ILoader: ...

    @abstractmethod
    def plans(self, inputs: PlanInputsDto, improvements: StoreImprovementsDto | None) -> Plans: ...

    @abstractmethod
    def hostname(self) -> str: ...

    @abstractmethod
    def rows_read(self) -> int:
        """Rows (MySQL) or documents (MongoDB) the engine has read since it started."""

    @abstractmethod
    def server_state(self) -> dict[str, Any]: ...
