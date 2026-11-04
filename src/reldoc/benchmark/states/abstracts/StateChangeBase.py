from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, ClassVar

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.benchmark.states.State import State
    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.framework.core.config.enums.Target import Target
    from reldoc.workload.contracts.IProbedStore import IProbedStore
    from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

type Stores = dict[Target, IProbedStore]


class StateChangeBase(ABC):
    LABEL: ClassVar[str]

    def __init__(self, workbench: Workbench) -> None:
        self._workbench = workbench

    @abstractmethod
    def states(self) -> list[State]: ...

    @abstractmethod
    def apply(self, state: State) -> Stores: ...

    @abstractmethod
    def improvements(self, state: State) -> StoreImprovementsDto | None: ...

    @abstractmethod
    def restore(self) -> None: ...

    def prepare(self) -> dict[str, Any]:
        return {}

    @staticmethod
    def cumulative(steps: Sequence[int]) -> list[State]:
        return [tuple(steps[:size]) for size in range(len(steps) + 1)]
