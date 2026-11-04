from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.benchmark.states.abstracts.StateChangeBase import StateChangeBase

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.benchmark.states.abstracts.StateChangeBase import Stores
    from reldoc.benchmark.states.State import State
    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto


class IndexStateChange(StateChangeBase):
    LABEL = "indexes"

    def __init__(self, workbench: Workbench, groups: Sequence[int]) -> None:
        super().__init__(workbench)
        self._groups = groups
        self._managers = [kit.index_manager() for kit in workbench.kits]
        self._stores: Stores = {kit.target: kit.store() for kit in workbench.kits}

    @override
    def states(self) -> list[State]:
        return self.cumulative(self._groups)

    @override
    def apply(self, state: State) -> Stores:
        for manager in self._managers:
            manager.set_groups(state)
        return self._stores

    @override
    def improvements(self, state: State) -> StoreImprovementsDto | None:
        return None

    @override
    def restore(self) -> None:
        for manager in self._managers:
            manager.set_groups(())
