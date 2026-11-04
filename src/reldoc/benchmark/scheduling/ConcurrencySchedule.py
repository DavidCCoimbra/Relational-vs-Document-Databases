from __future__ import annotations

import random
from typing import TYPE_CHECKING

from reldoc.benchmark.scheduling.BalancedOrder import BalancedOrder
from reldoc.benchmark.scheduling.dtos.PlannedConcurrencyRunDto import PlannedConcurrencyRunDto

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.benchmark.concurrency.enums.MovieChoice import MovieChoice
    from reldoc.framework.core.config.enums.Target import Target


class ConcurrencySchedule:
    @staticmethod
    def build(
        targets: Sequence[Target],
        client_counts: Sequence[int],
        choices: Sequence[MovieChoice],
        *,
        blocks: int,
        seed: int,
    ) -> list[PlannedConcurrencyRunDto]:
        BalancedOrder.require_even(blocks)
        rng = random.Random(seed)  # noqa: S311 - repeatable order, not security
        runs = [
            PlannedConcurrencyRunDto(
                -1, target, max(client_counts), choices[0], measured=False, seed=seed
            )
            for target in targets
        ]
        combinations = [(clients, choice) for clients in client_counts for choice in choices]
        for block in range(blocks):
            order = BalancedOrder.alternated(targets, block)
            for position, (clients, choice) in enumerate(
                rng.sample(combinations, len(combinations))
            ):
                run_seed = BalancedOrder.run_seed(seed, block * len(combinations) + position)
                runs.extend(
                    PlannedConcurrencyRunDto(
                        block, target, clients, choice, measured=True, seed=run_seed
                    )
                    for target in order
                )
        return runs
