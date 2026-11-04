from __future__ import annotations

import statistics
import time
from dataclasses import asdict
from typing import TYPE_CHECKING, ClassVar, override

from reldoc.benchmark.analytics.AnalyticsCallDto import AnalyticsCallDto
from reldoc.benchmark.analytics.AnalyticsOutcomeDto import AnalyticsOutcomeDto
from reldoc.benchmark.analytics.AnalyticsSummaryDto import AnalyticsSummaryDto
from reldoc.benchmark.measurement.IMeasurement import IMeasurement
from reldoc.benchmark.measurement.LatencyStats import LatencyStats
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.benchmark.scheduling.BalancedOrder import BalancedOrder
from reldoc.framework.core.config.Target import Target

if TYPE_CHECKING:
    from reldoc.benchmark.reporting.DatabaseCpuMeter import CpuMeter
    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.workload.contracts.IMovieReader import IMovieReader
    from reldoc.workload.improvements.StoreImprovements import StoreImprovements


class AnalyticsMeasurement(IMeasurement[AnalyticsOutcomeDto]):
    RUNS: ClassVar[int] = 30
    WARMUP: ClassVar[int] = 3

    def __init__(
        self,
        workbench: Workbench,
        *,
        runs: int = RUNS,
        warmup: int = WARMUP,
        improvements: StoreImprovements | None = None,
    ) -> None:
        self._workbench = workbench
        self._runs = runs
        self._warmup = warmup
        self._improvements = improvements

    @override
    def run(self) -> AnalyticsOutcomeDto:
        workbench = self._workbench
        stores = {kit.target: kit.store(self._improvements) for kit in workbench.kits}
        meters = {
            kit.target: DatabaseCpuMeter.for_target(workbench, kit.target) for kit in workbench.kits
        }
        calls: list[AnalyticsCallDto] = []
        improvements = None if self._improvements is None else asdict(self._improvements)
        try:
            with MeasurementReport(
                workbench,
                "analytics",
                runs=self._runs,
                warmup=self._warmup,
                improvements=improvements,
            ) as report:
                for index in range(self._warmup + self._runs):
                    for target in BalancedOrder.alternated(Target.all(), index):
                        calls.append(self._call(stores[target], meters[target], target, index))
                summaries = self.summarize(calls)
                report.body["calls"] = [asdict(call) for call in calls]
                report.body["summary"] = [asdict(summary) for summary in summaries]
        finally:
            for store in stores.values():
                store.close()
        return AnalyticsOutcomeDto(summaries, report.path)

    def _call(
        self, store: IMovieReader, meter: CpuMeter, target: Target, index: int
    ) -> AnalyticsCallDto:
        cpu_before = meter()
        start = time.perf_counter_ns()
        rows = len(store.ratings_per_year())
        elapsed_ns = time.perf_counter_ns() - start
        cpu_after = meter()
        cpu_ms = None if cpu_before is None or cpu_after is None else (cpu_after - cpu_before) / 1e3
        return AnalyticsCallDto(
            target, index, index >= self._warmup, elapsed_ns / 1e6, cpu_ms, rows
        )

    @staticmethod
    def summarize(calls: list[AnalyticsCallDto]) -> list[AnalyticsSummaryDto]:
        summaries = []
        for target in Target.all():
            measured = [call for call in calls if call.target == target and call.measured]
            if not measured:
                continue
            times = sorted(call.elapsed_ms for call in measured)
            cpu = [call.database_cpu_ms for call in measured if call.database_cpu_ms is not None]
            summaries.append(
                AnalyticsSummaryDto(
                    target=target,
                    runs=len(measured),
                    p50_ms=statistics.median(times),
                    p95_ms=LatencyStats.percentile(times, 0.95),
                    p99_ms=LatencyStats.percentile(times, 0.99),
                    min_ms=times[0],
                    max_ms=times[-1],
                    database_cpu_ms=statistics.median(cpu) if cpu else None,
                )
            )
        return summaries
