from __future__ import annotations

import math
import statistics
from typing import TYPE_CHECKING

from reldoc.benchmark.measurement.dtos.OperationSummaryDto import OperationSummaryDto

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.benchmark.measurement.dtos.SampleDto import SampleDto


class LatencyStats:
    @staticmethod
    def percentile(sorted_values: Sequence[float], share: float) -> float:
        index = max(0, min(len(sorted_values) - 1, math.ceil(share * len(sorted_values)) - 1))
        return sorted_values[index]

    @classmethod
    def by_kind(cls, samples: Sequence[SampleDto]) -> tuple[OperationSummaryDto, ...]:
        groups: dict[str, list[float]] = {}
        for sample in samples:
            groups.setdefault(sample.kind, []).append(sample.elapsed_ns / 1e6)
        summaries = []
        for kind, values in sorted(groups.items()):
            values.sort()
            summaries.append(
                OperationSummaryDto(
                    kind,
                    len(values),
                    statistics.median(values),
                    cls.percentile(values, 0.95),
                    cls.percentile(values, 0.99),
                )
            )
        return tuple(summaries)
