from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.benchmark.concurrency.dtos.ClientJobDto import ClientJobDto
    from reldoc.benchmark.concurrency.dtos.ExecutionResultDto import ExecutionResultDto
    from reldoc.benchmark.metrics.contracts.IRunObserver import IRunObserver
    from reldoc.benchmark.reporting.DatabaseCpuMeter import CpuMeter
    from reldoc.workload.contracts.IProbedStore import IProbedStore


class IClientExecution(ABC):
    @abstractmethod
    def run(
        self,
        store: IProbedStore,
        jobs: list[ClientJobDto],
        observer: IRunObserver,
        database_cpu: CpuMeter,
    ) -> ExecutionResultDto: ...
