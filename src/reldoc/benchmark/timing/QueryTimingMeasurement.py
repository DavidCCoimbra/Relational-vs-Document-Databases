from __future__ import annotations

import contextlib
import statistics
import time
from collections.abc import Sized
from dataclasses import asdict
from typing import TYPE_CHECKING, ClassVar, override

from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.benchmark.measurement.LatencyStats import LatencyStats
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.benchmark.scheduling.BalancedOrder import BalancedOrder
from reldoc.benchmark.timing.dtos.QueryTimingOutcomeDto import QueryTimingOutcomeDto
from reldoc.benchmark.timing.dtos.TimedCallDto import TimedCallDto
from reldoc.benchmark.timing.dtos.TimingSummaryDto import TimingSummaryDto
from reldoc.benchmark.timing.OperationOrder import OperationOrder
from reldoc.benchmark.timing.TimedSteps import TimedSteps
from reldoc.framework.core.config.enums.Target import Target
from reldoc.tuning.plans.PlanInputsFinder import PlanInputsFinder
from reldoc.workload.errors.NotFoundError import NotFoundError
from reldoc.workload.model.Ids import UserId

if TYPE_CHECKING:
    from reldoc.benchmark.reporting.DatabaseCpuMeter import CpuMeter
    from reldoc.benchmark.timing.dtos.TimedStepDto import TimedStepDto
    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
    from reldoc.workload.contracts.IProbedStore import IProbedStore
    from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto
    from reldoc.workload.model.Ids import PersonId


class QueryTimingMeasurement(IMeasurement[QueryTimingOutcomeDto]):
    RUNS: ClassVar[int] = 30
    WARMUP: ClassVar[int] = 3
    RESERVED_USER_BASE: ClassVar[int] = 9_200_000

    def __init__(  # noqa: PLR0913 - the parameters of a measurement, all keyword-only
        self,
        workbench: Workbench,
        *,
        runs: int = RUNS,
        warmup: int = WARMUP,
        improvements: StoreImprovementsDto | None = None,
        detailed: bool = False,
        inputs: PlanInputsDto | None = None,
        label: str = "",
        only: frozenset[str] = frozenset(),
    ) -> None:
        self._workbench = workbench
        self._runs = runs
        self._warmup = warmup
        self._improvements = improvements
        self._detailed = detailed
        self._inputs = inputs
        self._label = label
        self._only = only

    @override
    def run(self) -> QueryTimingOutcomeDto:
        workbench = self._workbench
        inputs = self._inputs or PlanInputsFinder.busiest(workbench.settings)
        stores = {kit.target: kit.store(self._improvements) for kit in workbench.kits}
        rows_read_meters: dict[Target, CpuMeter] = {
            kit.target: kit.rows_read if self._detailed else DatabaseCpuMeter.unknown
            for kit in workbench.kits
        }
        cpu_meters: dict[Target, CpuMeter] = {
            kit.target: DatabaseCpuMeter.for_target(workbench, kit.target)
            if self._detailed
            else DatabaseCpuMeter.unknown
            for kit in workbench.kits
        }
        calls: list[TimedCallDto] = []
        report = MeasurementReport(
            workbench,
            "time",
            runs=self._runs,
            warmup=self._warmup,
            detailed=self._detailed,
            inputs=asdict(inputs),
            improvements=asdict(self._improvements) if self._improvements else None,
            label=self._label,
            only=sorted(self._only, key=OperationOrder.key),
            indexes={kit.target: sorted(kit.index_manager().current()) for kit in workbench.kits},
        )
        BalancedOrder.require_even(self._runs)
        cast = self._cast_of(stores, inputs)
        with report:
            for run in range(self._warmup + self._runs):
                for target in BalancedOrder.alternated(Target.all(), run - self._warmup):
                    user = UserId(self.RESERVED_USER_BASE + run)
                    self._forget(stores[target], user)
                    steps = [
                        step
                        for step in TimedSteps.of(stores[target], inputs, user, seed=run, cast=cast)
                        if not self._only or step.operation in self._only
                    ]
                    try:
                        calls.extend(
                            self._call(
                                step, target, run, cpu_meters[target], rows_read_meters[target]
                            )
                            for step in steps
                        )
                    finally:
                        self._forget(stores[target], user)
            summaries = self.summarize(calls)
            report.body["summary"] = [asdict(summary) for summary in summaries]
            if self._detailed:
                report.body["calls"] = [asdict(call) for call in calls]
        return QueryTimingOutcomeDto(summaries, report.path)

    def _call(
        self,
        step: TimedStepDto,
        target: Target,
        run: int,
        cpu_meter: CpuMeter,
        rows_read_meter: CpuMeter,
    ) -> TimedCallDto:
        if step.setup is not None:
            step.setup()
        read_before = rows_read_meter()
        cpu_before = cpu_meter()
        start = time.perf_counter_ns()
        result = step.call()
        elapsed_ms = (time.perf_counter_ns() - start) / 1e6
        cpu_after = cpu_meter()
        read_after = rows_read_meter()
        if step.teardown is not None:
            step.teardown()
        cpu_usec = DatabaseCpuMeter.difference(cpu_before, cpu_after)
        cpu_ms = None if cpu_usec is None else cpu_usec / 1e3
        rows = len(result) if self._detailed and isinstance(result, Sized) else None
        rows_read = DatabaseCpuMeter.difference(read_before, read_after)
        return TimedCallDto(
            target, step.operation, run, run >= self._warmup, elapsed_ms, cpu_ms, rows, rows_read
        )

    @staticmethod
    def _forget(store: IProbedStore, user: UserId) -> None:
        with contextlib.suppress(NotFoundError):
            store.delete_user(user)
        store.delete_movie(TimedSteps.new_movie(user, ()).movie_id)

    @staticmethod
    def _cast_of(stores: dict[Target, IProbedStore], inputs: PlanInputsDto) -> tuple[PersonId, ...]:
        page = next(iter(stores.values())).movie_page(inputs.movie_id)
        return tuple(member.person_id for member in page.main_cast)

    @staticmethod
    def summarize(calls: list[TimedCallDto]) -> list[TimingSummaryDto]:
        groups: dict[tuple[str, Target], list[TimedCallDto]] = {}
        for call in calls:
            if call.measured:
                groups.setdefault((call.operation, call.target), []).append(call)
        summaries = []
        for (operation, target), measured in groups.items():
            times = sorted(call.elapsed_ms for call in measured)
            cpu = [call.database_cpu_ms for call in measured if call.database_cpu_ms is not None]
            summaries.append(
                TimingSummaryDto(
                    operation,
                    target,
                    len(measured),
                    statistics.median(times),
                    LatencyStats.percentile(times, 0.95),
                    statistics.median(cpu) if cpu else None,
                )
            )
        return sorted(
            summaries,
            key=lambda s: (OperationOrder.key(s.operation), Target.all().index(s.target)),
        )
