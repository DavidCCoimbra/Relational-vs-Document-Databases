from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence


class BatchSchedule:
    @staticmethod
    def build(
        batch_sizes: Sequence[int], worker_modes: Sequence[int], *, rounds: int, seed: int
    ) -> list[tuple[int, int, int]]:
        rng = random.Random(seed)  # noqa: S311 - reproducible order, not security
        combinations = [(size, workers) for size in batch_sizes for workers in worker_modes]
        return [
            (round_index, size, workers)
            for round_index in range(rounds)
            for size, workers in rng.sample(combinations, len(combinations))
        ]
