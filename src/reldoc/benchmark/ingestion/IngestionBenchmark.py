from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING

from reldoc.benchmark.ingestion.IngestionSampleDto import IngestionSampleDto
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.framework.core.bench.Stopwatch import Stopwatch
from reldoc.framework.core.errors.PipelineError import PipelineError

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from reldoc.benchmark.ingestion.IngestionReport import IngestionReport
    from reldoc.benchmark.ingestion.IngestionTarget import IngestionTarget
    from reldoc.benchmark.reporting.DatabaseCpuMeter import CpuMeter
    from reldoc.benchmark.scheduling.PlannedIngestionRunDto import PlannedIngestionRunDto
    from reldoc.framework.etl.contracts.ILoader import ILoader
    from reldoc.framework.etl.contracts.TableSet import TableSet

type LoaderFactory = Callable[[IngestionTarget, int], ILoader]

logger = logging.getLogger(__name__)


class IngestionBenchmark:
    def __init__(
        self,
        loader_factory: LoaderFactory,
        *,
        pause_s: float,
        sleep: Callable[[float], None] = time.sleep,
        cpu_meters: Mapping[IngestionTarget, CpuMeter] | None = None,
    ) -> None:
        self._loader_factory = loader_factory
        self._pause_s = pause_s
        self._sleep = sleep
        self._cpu_meters = cpu_meters or {}

    def run(
        self, schedule: Sequence[PlannedIngestionRunDto], tables: TableSet, report: IngestionReport
    ) -> None:
        for index, run in enumerate(schedule):
            logger.info("run %d of %d: %s", index + 1, len(schedule), run)
            for position, target in enumerate(run.targets):
                loader = self._loader_factory(target, run.workers)
                loader.prepare(tables)
                self._sleep(self._pause_s)
                meter = self._cpu_meters.get(target, DatabaseCpuMeter.unknown)
                database_start, client_start = meter(), time.process_time()
                with Stopwatch() as sw:
                    loader.load()
                client_cpu, database_end = time.process_time() - client_start, meter()
                database_cpu = (
                    None
                    if database_start is None or database_end is None
                    else (database_end - database_start) / 1e6
                )
                counts = dict(loader.count())
                expected = dict(loader.expected_counts(tables))
                if counts != expected:
                    msg = f"wrong counts in '{target.name}': {counts}, expected {expected}"
                    raise PipelineError(msg)
                report.samples.append(
                    IngestionSampleDto(
                        run.block,
                        run.workers,
                        target.name,
                        position,
                        run.measured,
                        sw.elapsed_ns,
                        client_cpu,
                        database_cpu,
                    )
                )
