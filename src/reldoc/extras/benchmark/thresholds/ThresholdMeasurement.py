from __future__ import annotations

import time
from dataclasses import asdict
from typing import TYPE_CHECKING, ClassVar, override

from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.extras.benchmark.thresholds.BatchSizeSweep import BatchSizeSweep
from reldoc.extras.benchmark.thresholds.dtos.ThresholdOutcomeDto import ThresholdOutcomeDto
from reldoc.extras.benchmark.thresholds.ParseSweep import ParseSweep
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.etl.parquet.ParquetStore import ParquetStore

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.extras.benchmark.thresholds.dtos.BatchSampleDto import BatchSampleDto
    from reldoc.framework.etl.contracts.ILoader import ILoader


class ThresholdMeasurement(IMeasurement[ThresholdOutcomeDto]):
    BATCH_SCALE: ClassVar[tuple[int, ...]] = (250, 500, 1_000, 2_500, 5_000, 10_000, 25_000, 50_000)
    BATCH_WORKER_MODES: ClassVar[tuple[int, ...]] = (1, 4)
    BATCH_ROUNDS: ClassVar[int] = 4
    BATCH_PAUSE_S: ClassVar[float] = 2.0

    def __init__(
        self, workbench: Workbench, *, batch_sizes: Sequence[int], skip_parse: bool
    ) -> None:
        self._workbench = workbench
        self._batch_sizes = batch_sizes
        self._skip_parse = skip_parse

    @override
    def run(self) -> ThresholdOutcomeDto:
        workbench, app = self._workbench, self._workbench.settings.app
        tables = ParquetStore(app.clean_dir).read()
        parse = {} if self._skip_parse else ParseSweep.run(workbench.settings, tables)
        report = MeasurementReport(
            workbench,
            "thresholds",
            batch_sizes=list(self._batch_sizes),
            worker_modes=list(self.BATCH_WORKER_MODES),
            rounds=self.BATCH_ROUNDS,
        )
        report.body.update(parse)

        def save_progress(samples: Sequence[BatchSampleDto]) -> None:
            report.body["batch_samples"] = [asdict(sample) for sample in samples]
            report.save_progress()

        def factory(target: Target, workers: int, batch_size: int) -> ILoader:
            return workbench.kit(target).loader(batch_size=batch_size, workers=workers)

        sweep = BatchSizeSweep(
            factory, pause=lambda: time.sleep(self.BATCH_PAUSE_S), on_sample=save_progress
        )
        with report:
            samples = sweep.run(
                tables,
                targets=Target.all(),
                batch_sizes=self._batch_sizes,
                worker_modes=self.BATCH_WORKER_MODES,
                rounds=self.BATCH_ROUNDS,
                seed=app.workload_seed,
            )
            report.body.update(
                {
                    **{
                        f"batch_size_{target}": BatchSizeSweep.best(
                            samples, workers=1, target=target
                        )
                        for target in Target.all()
                    },
                    "batch_size_common": BatchSizeSweep.best(samples, workers=1),
                    "batch_samples": [asdict(sample) for sample in samples],
                }
            )
        return ThresholdOutcomeDto(report.body, report.path)
