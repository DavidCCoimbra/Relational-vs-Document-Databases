from __future__ import annotations

import statistics
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence


class ScaleChoice:
    @staticmethod
    def medians(samples: Mapping[int, Sequence[float]]) -> dict[int, float]:
        return {value: statistics.median(times) for value, times in samples.items()}

    @classmethod
    def lowest_median(cls, samples: Mapping[int, Sequence[float]]) -> int:
        by_value = cls.medians(samples)
        return min(sorted(by_value), key=lambda value: by_value[value])

    @classmethod
    def best_cutoff(
        cls,
        sequential: Mapping[int, Sequence[float]],
        parallel: Mapping[int, Sequence[float]],
    ) -> int:
        sequential_times = cls.medians(sequential)
        parallel_times = cls.medians(parallel)
        sizes = sorted(sequential_times)

        def total(cutoff: int) -> float:
            return sum(
                sequential_times[size] if size < cutoff else parallel_times[size] for size in sizes
            )

        return min(sizes, key=total)
