from __future__ import annotations

import logging
import time
from dataclasses import asdict
from typing import TYPE_CHECKING, Any, ClassVar, override

from reldoc.benchmark.concurrency.ClientRunner import ClientRunner
from reldoc.benchmark.concurrency.enums.MovieChoice import MovieChoice
from reldoc.benchmark.concurrency.ProcessClientExecution import ProcessClientExecution
from reldoc.benchmark.concurrency.WorkloadDataLoader import WorkloadDataLoader
from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.extras.benchmark.concurrency.dtos.SettleOutcomeDto import SettleOutcomeDto
from reldoc.extras.benchmark.concurrency.dtos.SettleRoundDto import SettleRoundDto

if TYPE_CHECKING:
    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

logger = logging.getLogger(__name__)


class SettleMeasurement(IMeasurement[SettleOutcomeDto]):
    MINUTES: ClassVar[float] = 40.0
    CLIENTS: ClassVar[int] = 8
    ROUND_S: ClassVar[float] = 30.0

    def __init__(
        self,
        workbench: Workbench,
        *,
        minutes: float = MINUTES,
        clients: int = CLIENTS,
        round_s: float = ROUND_S,
        improvements: StoreImprovementsDto | None = None,
    ) -> None:
        self._workbench = workbench
        self._minutes = minutes
        self._clients = clients
        self._round_s = round_s
        self._improvements = improvements

    @override
    def run(self) -> SettleOutcomeDto:
        workbench, app = self._workbench, self._workbench.settings.app
        data = WorkloadDataLoader.load(workbench.settings)
        stores = {kit.target: kit.store(self._improvements) for kit in workbench.kits}
        execution = ProcessClientExecution(workbench.settings, self._improvements)
        runners = {
            kit.target: ClientRunner(
                execution, database_cpu=DatabaseCpuMeter.for_target(workbench, kit.target)
            )
            for kit in workbench.kits
        }
        turns = [(target, choice) for choice in MovieChoice for target in stores]
        rounds: list[SettleRoundDto] = []
        report = MeasurementReport(
            workbench,
            "settle",
            minutes=self._minutes,
            clients=self._clients,
            round_s=self._round_s,
            improvements=self._improvements is not None,
        )
        with report:
            records: list[dict[str, Any]] = []
            report.body["rounds"] = records
            deadline = time.monotonic() + self._minutes * 60
            index = 0
            while time.monotonic() < deadline:
                target, choice = turns[index % len(turns)]
                result = runners[target].run(
                    stores[target],
                    data,
                    clients=self._clients,
                    choice=choice,
                    duration_s=self._round_s,
                    seed=app.workload_seed + index,
                    block=-1,
                    measured=False,
                    target=target,
                )
                rounds.append(
                    SettleRoundDto(
                        target, choice.value, result.operations_per_s, result.database_cpu_cores
                    )
                )
                records.append(asdict(rounds[-1]))
                logger.info("settle round %d: %s", index + 1, rounds[-1])
                index += 1
        return SettleOutcomeDto(rounds, report.path)
