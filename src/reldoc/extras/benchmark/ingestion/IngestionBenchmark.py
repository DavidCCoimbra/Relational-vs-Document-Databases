from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING

from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.extras.benchmark.ingestion.dtos.IngestionSampleDto import IngestionSampleDto
from reldoc.extras.benchmark.measurement.TimedLoad import TimedLoad

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from reldoc.benchmark.reporting.DatabaseCpuMeter import CpuMeter
    from reldoc.extras.benchmark.ingestion.dtos.IngestionTargetDto import IngestionTargetDto
    from reldoc.extras.benchmark.scheduling.dtos.PlannedIngestionRunDto import (
        PlannedIngestionRunDto,
    )
    from reldoc.framework.etl.contracts.ILoader import ILoader
    from reldoc.framework.etl.contracts.TableSet import TableSet

type LoaderFactory = Callable[[IngestionTargetDto, int], ILoader]

logger = logging.getLogger(__name__)


class IngestionBenchmark:
    def __init__(
        self,
        loader_factory: LoaderFactory,
        *,
        pause_s: float,
        sleep: Callable[[float], None] = time.sleep,
        cpu_meters: Mapping[IngestionTargetDto, CpuMeter] | None = None,
    ) -> None:
        self._loader_factory = loader_factory
        self._pause_s = pause_s
        self._sleep = sleep
        self._cpu_meters = cpu_meters or {}

    def run(
        self,
        schedule: Sequence[PlannedIngestionRunDto],
        tables: TableSet,
        samples: list[IngestionSampleDto],
    ) -> None:
        for index, run in enumerate(schedule):
            logger.info("run %d of %d: %s", index + 1, len(schedule), run)
            for position, target in enumerate(run.targets):
                timed = TimedLoad.run(
                    self._loader_factory(target, run.workers),
                    tables,
                    label=f"'{target.name}'",
                    pause=lambda: self._sleep(self._pause_s),
                    meter=self._cpu_meters.get(target, DatabaseCpuMeter.unknown),
                )
                samples.append(
                    IngestionSampleDto(
                        run.block,
                        run.workers,
                        target.name,
                        position,
                        run.measured,
                        timed.elapsed_ns,
                        timed.client_cpu_s,
                        timed.database_cpu_s,
                    )
                )
