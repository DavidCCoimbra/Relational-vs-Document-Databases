from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
    from reldoc.workload.contracts.IMovieReader import IMovieReader


class IPlanCapture[T](ABC):
    @abstractmethod
    def capture(self, store: IMovieReader, inputs: PlanInputsDto) -> dict[str, list[T]]:
        """Runs R1 to R10 on the store and explains each statement it really sent."""
