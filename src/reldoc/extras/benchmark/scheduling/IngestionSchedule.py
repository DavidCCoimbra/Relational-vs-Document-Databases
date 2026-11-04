from __future__ import annotations

import random
from typing import TYPE_CHECKING, ClassVar

from reldoc.benchmark.scheduling.BalancedOrder import BalancedOrder
from reldoc.extras.benchmark.scheduling.dtos.PlannedIngestionRunDto import PlannedIngestionRunDto

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.extras.benchmark.ingestion.dtos.IngestionTargetDto import IngestionTargetDto


class IngestionSchedule:
    SEQUENTIAL: ClassVar[int] = 1

    @classmethod
    def build(
        cls,
        targets: Sequence[IngestionTargetDto],
        parallel_modes: Sequence[int],
        *,
        blocks: int,
        warmup: int,
        seed: int,
    ) -> list[PlannedIngestionRunDto]:
        BalancedOrder.require_even(blocks)
        modes = [cls.SEQUENTIAL, *parallel_modes]
        runs = [
            PlannedIngestionRunDto(-1, workers, tuple(targets), measured=False)
            for _ in range(warmup)
            for workers in modes
        ]
        if not parallel_modes:
            return [
                *runs,
                *(
                    PlannedIngestionRunDto(
                        block, cls.SEQUENTIAL, BalancedOrder.rotated(targets, block), measured=True
                    )
                    for block in range(blocks)
                ),
            ]
        rng = random.Random(seed)  # noqa: S311 - reproducible order, not security
        turns = dict.fromkeys(modes, 0)
        for block in range(blocks):
            for parallel in rng.sample(list(parallel_modes), len(parallel_modes)):
                pair = (cls.SEQUENTIAL, parallel) if block % 2 == 0 else (parallel, cls.SEQUENTIAL)
                for workers in pair:
                    order = BalancedOrder.rotated(targets, turns[workers])
                    turns[workers] += 1
                    runs.append(PlannedIngestionRunDto(block, workers, order, measured=True))
        return runs
