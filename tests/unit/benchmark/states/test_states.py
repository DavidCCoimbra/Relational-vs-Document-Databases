from __future__ import annotations

from reldoc.benchmark.concurrency.dtos.ConcurrencyResultDto import ConcurrencyResultDto
from reldoc.benchmark.measurement.dtos.OperationSummaryDto import OperationSummaryDto
from reldoc.benchmark.scheduling.StateSchedule import StateSchedule
from reldoc.benchmark.states.abstracts.StateChangeBase import StateChangeBase
from reldoc.benchmark.states.dtos.StateRunDto import StateRunDto
from reldoc.benchmark.states.StateMeasurement import StateMeasurement
from reldoc.benchmark.states.StateSummarizer import StateSummarizer
from reldoc.framework.core.config.enums.Target import Target
from reldoc.workload.concurrency.dtos.ContentionDto import ContentionDto


def test_states_are_cumulative_from_none() -> None:
    assert StateChangeBase.cumulative([3, 1, 2]) == [(), (3,), (3, 1), (3, 1, 2)]


def run(state: tuple[int, ...], ops: float, p50: float, *, measured: bool = True) -> StateRunDto:
    result = ConcurrencyResultDto(
        Target.MYSQL,
        4,
        "uniform",
        0,
        measured,
        1.0,
        1,
        ops,
        1,
        ContentionDto(0),
        0.1,
        4,
        None,
        0,
        (OperationSummaryDto("R1", 1, p50, p50, p50),),
    )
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


def test_catalog_writes_wait_for_the_last_run_of_each_state_in_each_block() -> None:
    schedule = StateSchedule.build(Target.all(), [(), (1,)], [1, 8], blocks=2, seed=7)

    closing = [i for i in range(len(schedule)) if StateMeasurement.closes_segment(schedule, i)]

    assert len(closing) == 4
    for index in closing:
        assert schedule[index].measured
    assert closing[-1] == len(schedule) - 1
