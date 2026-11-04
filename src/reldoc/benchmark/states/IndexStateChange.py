from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from reldoc.benchmark.states.StateChangeBase import StateChangeBase
from reldoc.tuning.indexes.IndexBuildTimer import IndexBuildTimer

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.benchmark.states.State import State
    from reldoc.benchmark.states.StateChangeBase import Stores
    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.workload.improvements.StoreImprovements import StoreImprovements


class IndexStateChange(StateChangeBase):
    LABEL = "indexes"

    def __init__(self, workbench: Workbench, groups: Sequence[int], *, build_repeats: int) -> None:
        super().__init__(workbench)
        self._groups = groups
        self._build_repeats = build_repeats
        self._managers = [kit.index_manager() for kit in workbench.kits]
        self._stores: Stores = {kit.target: kit.store() for kit in workbench.kits}

    @override
    def states(self) -> list[State]:
        return self.cumulative(self._groups)

    @override
    def prepare(self) -> dict[str, Any]:
        builds = {
            kit.target: IndexBuildTimer.median_times(
                kit.index_manager(), self._groups, repeats=self._build_repeats
            )
            for kit in self._workbench.kits
        }
        return {"build_seconds_by_group": builds}

    @override
    def apply(self, state: State) -> Stores:
        for manager in self._managers:
            manager.set_groups(state)
        return self._stores

    @override
    def improvements(self, state: State) -> StoreImprovements | None:
        return None

    @override
    def restore(self) -> None:
        for manager in self._managers:
            manager.set_groups(())
