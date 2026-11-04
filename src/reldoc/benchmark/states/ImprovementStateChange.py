from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from reldoc.benchmark.states.abstracts.StateChangeBase import StateChangeBase
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto
from reldoc.workload.improvements.enums.Improvement import Improvement

if TYPE_CHECKING:
    from reldoc.benchmark.states.abstracts.StateChangeBase import Stores
    from reldoc.benchmark.states.State import State
    from reldoc.bootstrap.Workbench import Workbench


class ImprovementStateChange(StateChangeBase):
    LABEL = "improvements"

    def __init__(self, workbench: Workbench) -> None:
        super().__init__(workbench)
        self._managers = [kit.index_manager() for kit in workbench.kits]
        self._averages = [kit.stored_average() for kit in workbench.kits]
        self._stores: Stores = {}

    @override
    def states(self) -> list[State]:
        return self.cumulative(Improvement.all())

    @override
    def prepare(self) -> dict[str, Any]:
        for manager in self._managers:
            manager.set_groups(IndexCatalog.KEPT)
        return {"index_groups": list(IndexCatalog.KEPT)}

    @override
    def improvements(self, state: State) -> StoreImprovementsDto:
        return StoreImprovementsDto.from_numbers(state)

    @override
    def apply(self, state: State) -> Stores:
        for store in self._stores.values():
            store.close()
        improvements = self.improvements(state)
        for average in self._averages:
            if improvements.stored_average:
                average.apply()
            else:
                average.remove()
        self._stores = {kit.target: kit.store(improvements) for kit in self._workbench.kits}
        return self._stores

    @override
    def restore(self) -> None:
        for average in self._averages:
            average.remove()
        for manager in self._managers:
            manager.set_groups(())
