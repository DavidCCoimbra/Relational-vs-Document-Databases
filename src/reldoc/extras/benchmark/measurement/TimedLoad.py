from __future__ import annotations

import gc
import time
from typing import TYPE_CHECKING

from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.extras.benchmark.measurement.dtos.TimedLoadDto import TimedLoadDto
from reldoc.framework.core.bench.Stopwatch import Stopwatch
from reldoc.framework.core.errors.PipelineError import PipelineError

if TYPE_CHECKING:
    from collections.abc import Callable

    from reldoc.benchmark.reporting.DatabaseCpuMeter import CpuMeter
    from reldoc.framework.etl.contracts.ILoader import ILoader
    from reldoc.framework.etl.contracts.TableSet import TableSet


class TimedLoad:
    @staticmethod
    def run(
        loader: ILoader,
        tables: TableSet,
        *,
        label: str,
        pause: Callable[[], None],
        meter: CpuMeter = DatabaseCpuMeter.unknown,
    ) -> TimedLoadDto:
        loader.prepare(tables)
        pause()
        gc.collect()
        database_start, client_start = meter(), time.process_time()
        with Stopwatch() as sw:
            loader.load()
        client_cpu, database_end = time.process_time() - client_start, meter()
        counts, expected = dict(loader.count()), dict(loader.expected_counts(tables))
        if counts != expected:
            msg = f"wrong counts in {label}: {counts}, expected {expected}"
            raise PipelineError(msg)
        loader.finish()
        database_cpu = (
            None
            if database_start is None or database_end is None
            else (database_end - database_start) / 1e6
        )
        return TimedLoadDto(sw.elapsed_ns, client_cpu, database_cpu)
