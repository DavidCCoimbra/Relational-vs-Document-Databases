from __future__ import annotations

import random
from typing import TYPE_CHECKING

from reldoc.benchmark.scheduling.BalancedOrder import BalancedOrder
from reldoc.benchmark.scheduling.dtos.PlannedStateRunDto import PlannedStateRunDto

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.benchmark.states.State import State
    from reldoc.framework.core.config.enums.Target import Target


class StateSchedule:
    @staticmethod
    def build(
        targets: Sequence[Target],
        states: Sequence[State],
        client_counts: Sequence[int],
        *,
        blocks: int,
        seed: int,
    ) -> list[PlannedStateRunDto]:
        BalancedOrder.require_even(blocks)
        rng = random.Random(seed)  # noqa: S311 - repeatable order, not security
        positions = {clients: position for position, clients in enumerate(client_counts)}
        runs: list[PlannedStateRunDto] = []
        for block in range(blocks):
            order = BalancedOrder.alternated(targets, block)
            for state in rng.sample(list(states), len(states)):
                runs.extend(
                    PlannedStateRunDto(
                        block, state, target, max(client_counts), measured=False, seed=seed
                    )
                    for target in order
                )
                for clients in rng.sample(list(client_counts), len(client_counts)):
                    run = block * len(client_counts) + positions[clients]
                    run_seed = BalancedOrder.run_seed(seed, run)
                    runs.extend(
                        PlannedStateRunDto(
                            block, state, target, clients, measured=True, seed=run_seed
                        )
                        for target in order
                    )
        return runs
