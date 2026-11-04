from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING, override

from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.extras.benchmark.ingestion.dtos.IngestionOutcomeDto import IngestionOutcomeDto
from reldoc.extras.benchmark.ingestion.dtos.IngestionTargetDto import IngestionTargetDto
from reldoc.extras.benchmark.ingestion.IngestionBenchmark import IngestionBenchmark
from reldoc.extras.benchmark.ingestion.IngestionSummarizer import IngestionSummarizer
from reldoc.extras.benchmark.scheduling.IngestionSchedule import IngestionSchedule
from reldoc.framework.etl.parquet.ParquetStore import ParquetStore

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.extras.benchmark.ingestion.dtos.IngestionSampleDto import IngestionSampleDto
    from reldoc.framework.etl.contracts.ILoader import ILoader


class IngestionMeasurement(IMeasurement[IngestionOutcomeDto]):
    def __init__(  # noqa: PLR0913 - the parameters of a measurement, all keyword-only
        self,
        workbench: Workbench,
        *,
        targets: Sequence[IngestionTargetDto] | None = None,
        modes: Sequence[int],
        blocks: int,
        warmup: int,
        pause_s: float,
        common_batch_size: int | None,
    ) -> None:
        self._workbench = workbench
        self._targets = targets or IngestionTargetDto.databases()
        self._modes = modes
        self._blocks = blocks
        self._warmup = warmup
        self._pause_s = pause_s
        self._common_batch_size = common_batch_size

    @override
    def run(self) -> IngestionOutcomeDto:
        workbench, app = self._workbench, self._workbench.settings.app
        schedule = IngestionSchedule.build(
            self._targets,
            self._modes,
            blocks=self._blocks,
            warmup=self._warmup,
            seed=app.workload_seed,
        )
        meters = {
            target: DatabaseCpuMeter.for_target(workbench, target.target)
            for target in self._targets
        }
        samples: list[IngestionSampleDto] = []
        report = MeasurementReport(
            workbench,
            "ingestion",
            batch_sizes={
                f"{target.name}_{workers}": self._batch_size(target, workers)
                for target in self._targets
                for workers in (IngestionSchedule.SEQUENTIAL, *self._modes)
            },
            pause_s=self._pause_s,
        )
        with report:
            try:
                tables = ParquetStore(app.clean_dir).read()
                benchmark = IngestionBenchmark(
                    self._loader, pause_s=self._pause_s, cpu_meters=meters
                )
                benchmark.run(schedule, tables, samples)
            finally:
                summary = IngestionSummarizer.summarize(samples)
                report.body["samples"] = [asdict(sample) for sample in samples]
                report.body["summary"] = [asdict(item) for item in summary]
        return IngestionOutcomeDto(samples, summary, report.path)

    def _batch_size(self, target: IngestionTargetDto, workers: int) -> int:
        app = self._workbench.settings.app
        return self._common_batch_size or app.batch_size(target.target, workers)

    def _loader(self, target: IngestionTargetDto, workers: int) -> ILoader:
        size = self._batch_size(target, workers)
        kit = self._workbench.kit(target.target)
        return kit.loader(batch_size=size, workers=workers, bulk=target.bulk)
