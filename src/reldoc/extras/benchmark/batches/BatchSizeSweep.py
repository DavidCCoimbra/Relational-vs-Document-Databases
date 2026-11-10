from __future__ import annotations

import random
import statistics
from typing import TYPE_CHECKING

from reldoc.benchmark.scheduling.BalancedOrder import BalancedOrder
from reldoc.extras.benchmark.batches.dtos.BatchSampleDto import BatchSampleDto
from reldoc.extras.benchmark.measurement.TimedLoad import TimedLoad

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from reldoc.framework.core.config.enums.Target import Target
    from reldoc.framework.etl.contracts.ILoader import ILoader
    from reldoc.framework.etl.contracts.TableSet import TableSet

type BatchLoaderFactory = Callable[[Target, int], ILoader]


class BatchSizeSweep:
    def __init__(self, factory: BatchLoaderFactory, *, pause: Callable[[], None]) -> None:
        self._factory = factory
        self._pause = pause

    def run(
        self,
        tables: TableSet,
        *,
        targets: Sequence[Target],
        batch_sizes: Sequence[int],
        rounds: int,
        seed: int,
    ) -> list[BatchSampleDto]:
        rng = random.Random(seed)  # noqa: S311 - reproducible order, not security
        samples: list[BatchSampleDto] = []
        for round_index in range(rounds):
            for size in rng.sample(list(batch_sizes), len(batch_sizes)):
                for position, target in enumerate(BalancedOrder.alternated(targets, round_index)):
                    timed = TimedLoad.run(
                        self._factory(target, size),
                        tables,
                        label=f"{target} with batch {size}",
                        pause=self._pause,
                    )
                    samples.append(
                        BatchSampleDto(round_index, size, target, position, timed.elapsed_ns)
                    )
        return samples

    @staticmethod
    def medians_s(samples: Sequence[BatchSampleDto]) -> dict[str, dict[int, float]]:
        times: dict[str, dict[int, list[float]]] = {}
        for sample in samples:
            by_size = times.setdefault(str(sample.target), {})
            by_size.setdefault(sample.batch_size, []).append(sample.elapsed_ns / 1e9)
        return {
            target: {size: statistics.median(values) for size, values in sorted(by_size.items())}
            for target, by_size in times.items()
        }

    @classmethod
    def best(cls, samples: Sequence[BatchSampleDto]) -> dict[str, int]:
        return {
            target: min(by_size, key=lambda size: by_size[size])
            for target, by_size in cls.medians_s(samples).items()
        }
