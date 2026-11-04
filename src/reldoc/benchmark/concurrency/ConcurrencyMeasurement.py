from __future__ import annotations

import logging
import time
from dataclasses import asdict
from typing import TYPE_CHECKING, override

from reldoc.benchmark.concurrency.ClientRunner import ClientRunner
from reldoc.benchmark.concurrency.dtos.ConcurrencyOutcomeDto import ConcurrencyOutcomeDto
from reldoc.benchmark.concurrency.enums.MovieChoice import MovieChoice
from reldoc.benchmark.concurrency.ProcessClientExecution import ProcessClientExecution
from reldoc.benchmark.concurrency.SimulatedClient import SimulatedClient
from reldoc.benchmark.concurrency.WorkloadDataLoader import WorkloadDataLoader
from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.benchmark.metrics.NullRunObserver import NullRunObserver
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.benchmark.reporting.EngineStateReader import EngineStateReader
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.benchmark.scheduling.ConcurrencySchedule import ConcurrencySchedule
from reldoc.framework.core.config.enums.Target import Target

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.benchmark.concurrency.contracts.IClientExecution import IClientExecution
    from reldoc.benchmark.concurrency.dtos.ConcurrencyResultDto import ConcurrencyResultDto
    from reldoc.benchmark.metrics.contracts.IRunObserver import IRunObserver
    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

logger = logging.getLogger(__name__)


class ConcurrencyMeasurement(IMeasurement[ConcurrencyOutcomeDto]):
    def __init__(  # noqa: PLR0913 - the parameters of a measurement, all keyword-only
        self,
        workbench: Workbench,
        *,
        clients: Sequence[int],
        blocks: int,
        duration_s: float,
        pause_s: float,
        observer: IRunObserver | None = None,
        execution: IClientExecution | None = None,
        improvements: StoreImprovementsDto | None = None,
        read_share: float = SimulatedClient.READ_SHARE,
    ) -> None:
        self._workbench = workbench
        self._clients = clients
        self._blocks = blocks
        self._duration_s = duration_s
        self._pause_s = pause_s
        self._observer = observer
        self._execution = execution
        self._improvements = improvements
        self._read_share = read_share

    @override
    def run(self) -> ConcurrencyOutcomeDto:
        workbench, app = self._workbench, self._workbench.settings.app
        live = self._observer is not None
        execution = self._execution or ProcessClientExecution(
            workbench.settings, self._improvements
        )
        data = WorkloadDataLoader.load(workbench.settings)
        stores = {kit.target: kit.store(self._improvements) for kit in workbench.kits}
        runners = {
            kit.target: ClientRunner(
                execution,
                observer=self._observer or NullRunObserver(),
                database_cpu=DatabaseCpuMeter.for_target(workbench, kit.target),
            )
            for kit in workbench.kits
        }
        schedule = ConcurrencySchedule.build(
            Target.all(),
            self._clients,
            list(MovieChoice),
            blocks=self._blocks,
            seed=app.workload_seed,
        )
        results: list[ConcurrencyResultDto] = []
        engines: list[dict[str, object]] = []
        report = MeasurementReport(
            workbench,
            "concurrency",
            clients=list(self._clients),
            blocks=self._blocks,
            duration_s=self._duration_s,
            read_share=self._read_share,
            metrics_enabled=live,
            improvements=asdict(self._improvements) if self._improvements else None,
        )
        with report:
            records: list[dict[str, object]] = []
            report.body.update(results=records, engines=engines)
            for index, run in enumerate(schedule):
                logger.info("run %d of %d: %s", index + 1, len(schedule), run)
                time.sleep(self._pause_s)
                before = EngineStateReader.state(workbench)
                result = runners[run.target].run(
                    stores[run.target],
                    data,
                    clients=run.clients,
                    choice=run.choice,
                    duration_s=self._duration_s,
                    seed=run.seed,
                    block=run.block,
                    measured=run.measured,
                    target=run.target,
                    read_share=self._read_share,
                )
                results.append(result)
                records.append(result.record())
                engines.append(
                    {"run": index, "before": before, "after": EngineStateReader.state(workbench)}
                )
        return ConcurrencyOutcomeDto(results, report.path)
