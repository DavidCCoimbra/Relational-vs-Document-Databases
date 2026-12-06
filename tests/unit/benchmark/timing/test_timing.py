from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest

from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.benchmark.timing.dtos.TimedCallDto import TimedCallDto
from reldoc.benchmark.timing.OperationOrder import OperationOrder
from reldoc.benchmark.timing.QueryTimingMeasurement import QueryTimingMeasurement
from reldoc.benchmark.timing.TimedSteps import TimedSteps
from reldoc.framework.core.config.enums.Target import Target
from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
from reldoc.tuning.plans.PlannedOperations import PlannedOperations
from reldoc.workload.contracts.IProbedStore import IProbedStore
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import MovieId, PersonId, UserId

if TYPE_CHECKING:
    from collections.abc import Callable

INPUTS = PlanInputsDto(UserId(1), MovieId(862), PersonId(31), GeoPoint(-9.14, 38.72))
READS = list(PlannedOperations.of(MagicMock(), INPUTS))
WRITES = [
    step.operation
    for step in TimedSteps.of(MagicMock(), INPUTS, UserId(9))
    if step.operation.startswith("W")
]
MODULE = QueryTimingMeasurement.__module__


def test_the_steps_are_the_planned_reads_then_the_five_writes() -> None:
    steps = TimedSteps.of(MagicMock(), INPUTS, UserId(9))

    assert [step.operation for step in steps] == [*READS, *WRITES]


def test_w5_adds_a_movie_with_the_given_cast_and_deletes_it_outside_the_timed_call() -> None:
    store = MagicMock()
    cast = (PersonId(31), PersonId(12898))
    steps = {step.operation: step for step in TimedSteps.of(store, INPUTS, UserId(9), cast=cast)}

    steps["W5"].call()
    movie = store.add_movie.call_args.args[0]
    assert [credit.person_id for credit in movie.cast] == list(cast)
    assert [credit.order for credit in movie.cast] == [0, 1]
    store.delete_movie.assert_not_called()

    assert steps["W5"].teardown is not None
    steps["W5"].teardown()
    store.delete_movie.assert_called_once_with(movie.movie_id)


def test_w5_uses_a_movie_id_of_its_own_for_each_run() -> None:
    first = TimedSteps.new_movie(UserId(9_200_000), ())
    second = TimedSteps.new_movie(UserId(9_200_001), ())

    assert first.movie_id != second.movie_id


def test_the_writes_prepare_their_user_outside_the_timed_call() -> None:
    store = MagicMock()
    steps = {step.operation: step for step in TimedSteps.of(store, INPUTS, UserId(9))}

    assert steps["W1"].setup is not None
    steps["W1"].setup()
    store.add_user.assert_called_once_with(UserId(9), TimedSteps.RESERVED_LOCATION)
    store.rate_movie.assert_not_called()
    assert steps["W4"].setup is not None


def test_the_summary_leaves_the_warmup_out_and_sorts_by_operation() -> None:
    calls = [
        TimedCallDto(Target.MONGO, "R2", 0, measured=False, elapsed_ms=99.0),
        *(
            TimedCallDto(Target.MONGO, "R2", i, measured=True, elapsed_ms=float(i))
            for i in (1, 2, 3)
        ),
        TimedCallDto(Target.MYSQL, "R1", 1, measured=True, elapsed_ms=5.0, database_cpu_ms=2.0),
    ]

    summaries = QueryTimingMeasurement.summarize(calls)

    assert [(s.operation, s.target) for s in summaries] == [
        ("R1", Target.MYSQL),
        ("R2", Target.MONGO),
    ]
    assert (summaries[1].runs, summaries[1].p50_ms, summaries[1].p95_ms) == (3, 2.0, 3.0)
    assert summaries[0].database_cpu_ms == 2.0
    assert summaries[1].database_cpu_ms is None


def recorder(order: list[Target], target: Target) -> Callable[[], list[object]]:
    def call() -> list[object]:
        order.append(target)
        return []

    return call


def test_each_run_alternates_the_databases_and_cleans_up_its_user(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order: list[Target] = []
    kits = []
    for target in Target.all():
        store = MagicMock(spec=IProbedStore)
        store.ratings_per_year.side_effect = recorder(order, target)
        kit = MagicMock(target=target)
        kit.store.return_value = store
        kits.append(kit)
    report = MagicMock(path=Path("report.json"), body={})
    report.__enter__.return_value = report
    monkeypatch.setattr(f"{MODULE}.MeasurementReport", MagicMock(return_value=report))
    monkeypatch.setattr(DatabaseCpuMeter, "for_target", lambda *_: lambda: None)

    outcome = QueryTimingMeasurement(MagicMock(kits=kits), runs=2, warmup=0, inputs=INPUTS).run()

    first, second = Target.all()
    assert order == [first, second, second, first]
    assert {summary.runs for summary in outcome.summaries} == {2}
    assert len(outcome.summaries) == (len(READS) + len(WRITES)) * len(kits)


def test_the_reads_change_order_each_run_but_the_writes_keep_theirs() -> None:
    first = [step.operation for step in TimedSteps.of(MagicMock(), INPUTS, UserId(9), seed=1)]
    second = [step.operation for step in TimedSteps.of(MagicMock(), INPUTS, UserId(9), seed=2)]

    reads = len(READS)
    assert first[:reads] != second[:reads]
    assert sorted(first[:reads]) == sorted(READS)
    assert first[reads:] == second[reads:] == WRITES


def test_only_times_the_operations_asked_for(monkeypatch: pytest.MonkeyPatch) -> None:
    kits = []
    for target in Target.all():
        kit = MagicMock(target=target)
        kit.store.return_value = MagicMock(spec=IProbedStore)
        kits.append(kit)
    report = MagicMock(path=Path("report.json"), body={})
    report.__enter__.return_value = report
    monkeypatch.setattr(f"{MODULE}.MeasurementReport", MagicMock(return_value=report))

    outcome = QueryTimingMeasurement(
        MagicMock(kits=kits), runs=2, warmup=0, inputs=INPUTS, only=frozenset({"W5"})
    ).run()

    assert {summary.operation for summary in outcome.summaries} == {"W5"}
    for kit in kits:
        kit.store.return_value.rate_movie.assert_not_called()
        assert kit.store.return_value.add_movie.call_count == 2


def test_an_odd_number_of_runs_is_refused() -> None:
    with pytest.raises(ValueError, match="even"):
        QueryTimingMeasurement(MagicMock(kits=[]), runs=3, warmup=0, inputs=INPUTS).run()


def test_operations_are_ordered_by_kind_then_number_never_as_text() -> None:
    shuffled = ["W2", "R10", "R2", "W1", "R1", "R9"]

    assert OperationOrder.sort(shuffled) == ["R1", "R2", "R9", "R10", "W1", "W2"]
