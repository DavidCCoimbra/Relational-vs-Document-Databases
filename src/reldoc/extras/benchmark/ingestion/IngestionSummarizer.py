from __future__ import annotations

import statistics
from typing import TYPE_CHECKING

from reldoc.extras.benchmark.ingestion.dtos.ModeSummaryDto import ModeSummaryDto
from reldoc.extras.benchmark.scheduling.IngestionSchedule import IngestionSchedule

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.extras.benchmark.ingestion.dtos.IngestionSampleDto import IngestionSampleDto


class IngestionSummarizer:
    @staticmethod
    def summarize(samples: Sequence[IngestionSampleDto]) -> list[ModeSummaryDto]:
        groups: dict[tuple[str, int], list[float]] = {}
        for item in samples:
            if item.measured:
                groups.setdefault((item.target, item.workers), []).append(item.elapsed_ns / 1e9)
        baseline = {
            target: statistics.median(values)
            for (target, workers), values in groups.items()
            if workers == IngestionSchedule.SEQUENTIAL
        }
        return [
            ModeSummaryDto(
                target,
                workers,
                len(values),
                min(values),
                statistics.median(values),
                max(values),
                baseline[target] / statistics.median(values),
            )
            for (target, workers), values in sorted(groups.items())
        ]
