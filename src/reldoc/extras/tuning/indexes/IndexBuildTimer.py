from __future__ import annotations

import statistics
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Collection

    from reldoc.tuning.indexes.contracts.IIndexManager import IIndexManager


class IndexBuildTimer:
    @staticmethod
    def median_times(
        manager: IIndexManager, numbers: Collection[int], *, repeats: int
    ) -> dict[str, float]:
        """Each group built from nothing, the only comparable start; the median of `repeats`."""
        times: dict[str, float] = {}
        for number in numbers:
            samples = []
            for _ in range(repeats):
                manager.set_groups(())
                samples.append(manager.set_groups([number]))
            times[str(number)] = statistics.median(samples)
        manager.set_groups(())
        return times
