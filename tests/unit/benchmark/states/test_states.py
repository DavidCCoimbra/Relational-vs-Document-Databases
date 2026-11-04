from __future__ import annotations

from reldoc.benchmark.concurrency.ConcurrencyResult import ConcurrencyResult
from reldoc.benchmark.concurrency.OperationSummaryDto import OperationSummaryDto
from reldoc.benchmark.states.StateChangeBase import StateChangeBase
from reldoc.benchmark.states.StateRunDto import StateRunDto
from reldoc.benchmark.states.StateSummarizer import StateSummarizer
from reldoc.framework.core.config.Target import Target
from reldoc.workload.concurrency.Contention import Contention


def test_states_are_cumulative_from_none() -> None:
    assert StateChangeBase.cumulative([3, 1, 2]) == [(), (3,), (3, 1), (3, 1, 2)]


def run(state: tuple[int, ...], ops: float, p50: float, *, measured: bool = True) -> StateRunDto:
    result = ConcurrencyResult(
        Target.MYSQL, 4, "uniform", 0, measured, 1.0, 1, ops, 1, Contention(0), 0.1, 4, None, 0,
        (OperationSummaryDto("R1", 1, p50, p50, p50),),
    )  # fmt: skip
    return StateRunDto(state, result)


def test_the_summary_is_the_median_per_state_and_ignores_warmups() -> None:
    runs = [
        run((), 10, 1),
        run((), 30, 3),
        run((), 20, 2),
        run((1,), 50, 5),
        run((1,), 999, 9, measured=False),
    ]
    summary = {row.state: row for row in StateSummarizer.summarize(runs)}
    assert summary[()].operations_per_s == 20
    assert summary[()].p50_ms == {"R1": 2}
    assert summary[()].errors == 3
    assert summary[(1,)].operations_per_s == 50
