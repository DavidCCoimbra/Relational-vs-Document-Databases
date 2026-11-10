from __future__ import annotations

import time
from dataclasses import asdict
from typing import TYPE_CHECKING, ClassVar, override

from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.extras.benchmark.batches.BatchSizeSweep import BatchSizeSweep
from reldoc.extras.benchmark.batches.dtos.BatchSizeOutcomeDto import BatchSizeOutcomeDto
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.etl.parquet.ParquetStore import ParquetStore

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.extras.benchmark.batches.dtos.BatchSampleDto import BatchSampleDto
    from reldoc.framework.etl.contracts.ILoader import ILoader


class BatchSizeMeasurement(IMeasurement[BatchSizeOutcomeDto]):
    SEQUENTIAL: ClassVar[int] = 1

    def __init__(
        self, workbench: Workbench, *, batch_sizes: Sequence[int], rounds: int, pause_s: float
    ) -> None:
        self._workbench = workbench
        self._batch_sizes = batch_sizes
        self._rounds = rounds
        self._pause_s = pause_s

    @override
    def run(self) -> BatchSizeOutcomeDto:
        app = self._workbench.settings.app
        samples: list[BatchSampleDto] = []
        report = MeasurementReport(
            self._workbench,
            "batch-sizes",
            batch_sizes=list(self._batch_sizes),
            workers=self.SEQUENTIAL,
            rounds=self._rounds,
            pause_s=self._pause_s,
        )
        with report:
            try:
                sweep = BatchSizeSweep(self._loader, pause=lambda: time.sleep(self._pause_s))
                samples = sweep.run(
                    ParquetStore(app.clean_dir).read(),
                    targets=Target.all(),
                    batch_sizes=self._batch_sizes,
                    rounds=self._rounds,
                    seed=app.workload_seed,
                )
            finally:
                report.body["samples"] = [asdict(sample) for sample in samples]
                report.body["medians_s"] = BatchSizeSweep.medians_s(samples)
                report.body["best"] = BatchSizeSweep.best(samples)
        return BatchSizeOutcomeDto(
            samples, BatchSizeSweep.medians_s(samples), BatchSizeSweep.best(samples), report.path
        )

    def _loader(self, target: Target, batch_size: int) -> ILoader:
        kit = self._workbench.kit(target)
        return kit.loader(batch_size=batch_size, workers=self.SEQUENTIAL)
