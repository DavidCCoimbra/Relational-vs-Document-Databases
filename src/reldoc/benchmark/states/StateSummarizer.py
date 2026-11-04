from __future__ import annotations

import statistics
from typing import TYPE_CHECKING

from reldoc.benchmark.states.dtos.StateSummaryDto import StateSummaryDto

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.benchmark.concurrency.dtos.ConcurrencyResultDto import ConcurrencyResultDto
    from reldoc.benchmark.states.dtos.StateRunDto import StateRunDto
    from reldoc.benchmark.states.State import State
    from reldoc.framework.core.config.enums.Target import Target


class StateSummarizer:
    @staticmethod
    def summarize(runs: Sequence[StateRunDto]) -> list[StateSummaryDto]:
        groups: dict[tuple[State, Target, int], list[ConcurrencyResultDto]] = {}
        for run in runs:
            if run.result.measured:
                key = (run.state, run.result.target, run.result.clients)
                groups.setdefault(key, []).append(run.result)
        summary = []
        for (state, target, clients), results in sorted(groups.items()):
            latencies: dict[str, list[float]] = {}
            for result in results:
                for item in result.by_kind:
                    latencies.setdefault(item.kind, []).append(item.p50_ms)
            summary.append(
                StateSummaryDto(
                    state,
                    target,
                    clients,
                    statistics.median(result.operations_per_s for result in results),
                    sum(result.errors for result in results),
                    sum(result.total_mismatches for result in results),
                    {kind: statistics.median(values) for kind, values in sorted(latencies.items())},
                )
            )
        return summary
