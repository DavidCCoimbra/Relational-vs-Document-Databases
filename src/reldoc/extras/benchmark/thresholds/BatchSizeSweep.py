from __future__ import annotations

import statistics
from typing import TYPE_CHECKING

from reldoc.benchmark.scheduling.BalancedOrder import BalancedOrder
from reldoc.extras.benchmark.measurement.TimedLoad import TimedLoad
from reldoc.extras.benchmark.scheduling.BatchSchedule import BatchSchedule
from reldoc.extras.benchmark.thresholds.dtos.BatchSampleDto import BatchSampleDto

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from reldoc.framework.core.config.enums.Target import Target
    from reldoc.framework.etl.contracts.ILoader import ILoader
    from reldoc.framework.etl.contracts.TableSet import TableSet

type BatchLoaderFactory = Callable[[Target, int, int], ILoader]


class BatchSizeSweep:
    def __init__(
        self,
        factory: BatchLoaderFactory,
        *,
        pause: Callable[[], None],
        on_sample: Callable[[Sequence[BatchSampleDto]], None] | None = None,
    ) -> None:
        self._factory = factory
        self._pause = pause
        self._on_sample = on_sample

    def run(  # noqa: PLR0913 - the scales of the sweep, all keyword-only
        self,
        tables: TableSet,
        *,
        targets: Sequence[Target],
        batch_sizes: Sequence[int],
        worker_modes: Sequence[int],
        rounds: int,
        seed: int,
    ) -> list[BatchSampleDto]:
        samples: list[BatchSampleDto] = []
        for round_index, size, workers in BatchSchedule.build(
            batch_sizes, worker_modes, rounds=rounds, seed=seed
        ):
            for position, target in enumerate(BalancedOrder.alternated(targets, round_index)):
                timed = TimedLoad.run(
                    self._factory(target, workers, size),
                    tables,
                    label=f"{target} with batch {size} and {workers} workers",
                    pause=self._pause,
                )
                samples.append(
                    BatchSampleDto(round_index, size, workers, target, position, timed.elapsed_ns)
                )
                if self._on_sample is not None:
                    self._on_sample(samples)
        return samples

    @staticmethod
    def best(
        samples: Sequence[BatchSampleDto], *, workers: int, target: Target | None = None
    ) -> int:
        by_target: dict[tuple[Target, int], list[float]] = {}
        for sample in samples:
            if sample.workers == workers and target in (None, sample.target):
                by_target.setdefault((sample.target, sample.batch_size), []).append(
                    sample.elapsed_ns / 1e9
                )
        totals: dict[int, float] = {}
        for (_, size), times in by_target.items():
            totals[size] = totals.get(size, 0.0) + statistics.median(times)
        return min(sorted(totals), key=lambda size: totals[size])
