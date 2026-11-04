from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.tuning.plans.PlanInputsDto import PlanInputsDto
    from reldoc.workload.improvements.StoreImprovements import StoreImprovements


class IPlanCapture[T](ABC):
    @abstractmethod
    def capture(
        self, inputs: PlanInputsDto, improvements: StoreImprovements | None = None
    ) -> dict[str, list[T]]:
        """Runs R1 to R8 and explains each statement the store really sent."""
