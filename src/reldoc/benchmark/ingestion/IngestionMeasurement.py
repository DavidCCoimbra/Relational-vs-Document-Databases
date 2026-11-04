from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, override

from reldoc.benchmark.ingestion.IngestionBenchmark import IngestionBenchmark
from reldoc.benchmark.ingestion.IngestionOutcomeDto import IngestionOutcomeDto
from reldoc.benchmark.ingestion.IngestionReport import IngestionReport
from reldoc.benchmark.ingestion.IngestionTarget import IngestionTarget
from reldoc.benchmark.measurement.IMeasurement import IMeasurement
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.benchmark.reporting.EnvironmentSnapshot import EnvironmentSnapshot
from reldoc.benchmark.scheduling.IngestionSchedule import IngestionSchedule
from reldoc.framework.etl.parquet.ParquetStore import ParquetStore
from reldoc.ingestion.mysql.BulkLoad import BulkLoad

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.framework.etl.contracts.ILoader import ILoader


class IngestionMeasurement(IMeasurement[IngestionOutcomeDto]):
    def __init__(  # noqa: PLR0913 - the parameters of a measurement, all keyword-only
        self,
        workbench: Workbench,
        *,
        targets: Sequence[IngestionTarget] | None = None,
        modes: Sequence[int],
        blocks: int,
        warmup: int,
        pause_s: float,
        common_batch_size: int | None,
    ) -> None:
        self._workbench = workbench
        self._targets = targets or IngestionTarget.databases()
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
        report = IngestionReport(
            datetime.now(UTC),
            app.level.value,
            app.sample_seed,
            app.workload_seed,
            app.code_version,
            {
                f"{target.name}_{workers}": self._batch_size(target, workers)
                for target in self._targets
                for workers in (IngestionSchedule.SEQUENTIAL, *self._modes)
            },
            self._pause_s,
        )
        report.environment = EnvironmentSnapshot.take()
        meters = {
            target: DatabaseCpuMeter.for_target(workbench, target.target)
            for target in self._targets
        }
        try:
            tables = ParquetStore(app.clean_dir).read()
            benchmark = IngestionBenchmark(self._loader, pause_s=self._pause_s, cpu_meters=meters)
            benchmark.run(schedule, tables, report)
            report.status = "succeeded"
        except Exception as exc:
            report.status = "failed"
            report.error = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            path = report.write(app.manifests_dir)
        return IngestionOutcomeDto(report, path)

    def _batch_size(self, target: IngestionTarget, workers: int) -> int:
        app = self._workbench.settings.app
        return self._common_batch_size or app.batch_size(target.target, workers)

    def _loader(self, target: IngestionTarget, workers: int) -> ILoader:
        size = self._batch_size(target, workers)
        if target.bulk is BulkLoad.NONE:
            return self._workbench.kit(target.target).loader(batch_size=size, workers=workers)
        return self._workbench.mysql.loader(batch_size=size, workers=workers, bulk=target.bulk)
