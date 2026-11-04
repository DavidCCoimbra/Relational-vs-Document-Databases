from __future__ import annotations

import queue
import random
from typing import TYPE_CHECKING, override
from unittest.mock import MagicMock

import pytest

from reldoc.benchmark.concurrency.ClientOutcomeDto import ClientOutcomeDto
from reldoc.benchmark.concurrency.ClientRunner import ClientRunner
from reldoc.benchmark.concurrency.ConcurrencyResult import ConcurrencyResult
from reldoc.benchmark.concurrency.ExecutionResultDto import ExecutionResultDto
from reldoc.benchmark.concurrency.IClientExecution import IClientExecution
from reldoc.benchmark.concurrency.LatencyStats import LatencyStats
from reldoc.benchmark.concurrency.LostUpdateMeasurement import LostUpdateMeasurement
from reldoc.benchmark.concurrency.MovieChoice import MovieChoice
from reldoc.benchmark.concurrency.ProcessClientExecution import ProcessClientExecution
from reldoc.benchmark.concurrency.SampleDto import SampleDto
from reldoc.benchmark.concurrency.SimulatedClient import SimulatedClient
from reldoc.benchmark.concurrency.WorkloadData import WorkloadData
from reldoc.framework.core.config.Target import Target
from reldoc.framework.core.errors.ReldocError import ReldocError
from reldoc.workload.concurrency.Contention import Contention
from reldoc.workload.contracts.IProbedStore import IProbedStore
from reldoc.workload.model.Ids import MovieId, PersonId, UserId

if TYPE_CHECKING:
    from reldoc.benchmark.concurrency.ClientJobDto import ClientJobDto
    from reldoc.benchmark.metrics.IRunObserver import IRunObserver
    from reldoc.benchmark.reporting.DatabaseCpuMeter import CpuMeter
    from reldoc.framework.core.config.Settings import Settings

DATA = WorkloadData(
    movies=tuple(MovieId(m) for m in range(1, 201)),
    popular_movies=tuple(MovieId(m) for m in range(200, 0, -1)),
    users=(UserId(1), UserId(2)),
    people=(PersonId(10), PersonId(11)),
)

# --- LatencyStats -----------------------------------------------------------


def test_the_percentile_is_the_nearest_rank() -> None:
    values = [float(v) for v in range(1, 101)]
    assert LatencyStats.percentile(values, 0.95) == 95.0
    assert LatencyStats.percentile([3.0], 0.99) == 3.0


@pytest.mark.parametrize(("size", "p95"), [(20, 19.0), (30, 29.0)])
def test_the_p95_rounds_the_rank_up(size: int, p95: float) -> None:
    values = [float(i) for i in range(1, size + 1)]

    assert LatencyStats.percentile(values, 0.95) == p95


def test_latencies_are_summarised_per_kind_in_milliseconds() -> None:
    samples = [SampleDto("R1", 1_000_000), SampleDto("R1", 3_000_000), SampleDto("W1", 2_000_000)]
    summary = LatencyStats.by_kind(samples)
    assert [(item.kind, item.count, item.p50_ms) for item in summary] == [
        ("R1", 2, 2.0),
        ("W1", 1, 2.0),
    ]


# --- ConcurrencyResult ------------------------------------------------------


def result(clients: int, client_cpu_cores: float, client_cpus: int) -> ConcurrencyResult:
    return ConcurrencyResult(
        Target.MYSQL, clients, "uniform", 0, measured=True, duration_s=1.0, operations=1,
        operations_per_s=1.0, errors=0, contention=Contention(0),
        client_cpu_cores=client_cpu_cores, client_cpus=client_cpus, database_cpu_cores=None,
        total_mismatches=0, by_kind=(),
    )  # fmt: skip


def test_the_client_share_is_of_the_cpus_the_clients_could_fill() -> None:
    assert result(2, 1.0, 8).client_cpu_share == 0.5
    assert result(16, 7.0, 8).client_bound
    assert not result(16, 6.0, 8).client_bound


def test_the_record_carries_the_derived_fields() -> None:
    record = result(2, 1.0, 8).record()
    assert record["client_cpu_share"] == 0.5
    assert record["client_bound"] is False


# --- WorkloadData -----------------------------------------------------------


def test_popular_choice_only_picks_the_hot_movies() -> None:
    pick = DATA.movie_picker(MovieChoice.POPULAR, random.Random(1))
    hot = set(DATA.popular_movies[: WorkloadData.HOT_MOVIES])
    assert {pick() for _ in range(500)} <= hot


def test_uniform_choice_reaches_the_whole_catalog() -> None:
    pick = DATA.movie_picker(MovieChoice.UNIFORM, random.Random(1))
    assert len({pick() for _ in range(2_000)}) > WorkloadData.HOT_MOVIES


# --- SimulatedClient --------------------------------------------------------


def run_client(store: MagicMock, operations: int, *, read_share: float) -> SimulatedClient:
    client = SimulatedClient(
        store, DATA, user_id=UserId(9), choice=MovieChoice.UNIFORM, seed=3, target="mysql",
        read_share=read_share,
    )  # fmt: skip
    left = [operations]

    def finished() -> bool:
        left[0] -= 1
        return left[0] < 0

    client.run(finished)
    return client


def test_every_operation_becomes_a_sample() -> None:
    client = run_client(MagicMock(), 50, read_share=SimulatedClient.READ_SHARE)
    assert len(client.samples) == 50
    assert {s.kind for s in client.samples} <= {*SimulatedClient.MIXED_READS, "W1", "W2", "W3"}


def test_the_mixed_workload_never_runs_the_full_aggregation() -> None:
    store = MagicMock()
    run_client(store, 200, read_share=1.0)
    store.ratings_per_year.assert_not_called()


def test_failures_count_as_errors_and_stay_in_the_samples() -> None:
    store = MagicMock()
    store.rate_movie.side_effect = ReldocError("conflict")
    client = run_client(store, 20, read_share=0.0)
    assert client.errors == 20
    assert len(client.samples) == 20


def test_an_unexpected_error_does_not_end_the_client() -> None:
    store = MagicMock()
    store.rate_movie.side_effect = OSError("driver")
    client = run_client(store, 5, read_share=0.0)
    assert client.errors == 5


# --- ClientRunner -----------------------------------------------------------


class FakeExecution(IClientExecution):
    def __init__(self) -> None:
        self.jobs: list[ClientJobDto] = []

    @override
    def run(
        self,
        store: IProbedStore,
        jobs: list[ClientJobDto],
        observer: IRunObserver,
        database_cpu: CpuMeter,
    ) -> ExecutionResultDto:
        self.jobs = jobs
        outcomes = [
            ClientOutcomeDto([SampleDto("R1", 1_000_000)] * 10, 1, 2, 0, 0, 0.5) for _ in jobs
        ]
        return ExecutionResultDto(outcomes, 2.0, 1_000_000, 4, retried_counted_by_clients=True)


def probed_store() -> MagicMock:
    store = MagicMock(spec=IProbedStore)
    store.contention.return_value = Contention(0, lock_waits=0)
    store.total_mismatches.return_value = 0
    return store


def test_the_runner_gives_each_client_its_own_user_and_seed_and_counts_only_successes() -> None:
    store, execution = probed_store(), FakeExecution()
    outcome = ClientRunner(execution).run(
        store, DATA, clients=3, choice=MovieChoice.UNIFORM, duration_s=1.0, seed=100, block=0,
        measured=True, target=Target.MONGO,
    )  # fmt: skip
    users = [UserId(ClientRunner.RESERVED_USER_BASE + i) for i in range(3)]
    assert [job.user_id for job in execution.jobs] == users
    assert [job.seed for job in execution.jobs] == [100, 101, 102]
    assert [c.args[0] for c in store.delete_user.call_args_list] == users
    assert outcome.operations == 27
    assert outcome.operations_per_s == 13.5
    assert outcome.errors == 3
    assert outcome.contention.retried_transactions == 6
    assert outcome.client_cpu_cores == 0.75
    assert outcome.database_cpu_cores == 0.5


def test_the_users_are_deleted_even_when_the_run_fails() -> None:
    store = probed_store()
    execution = MagicMock(spec=IClientExecution)
    execution.run.side_effect = RuntimeError("client died")
    with pytest.raises(RuntimeError):
        ClientRunner(execution).run(
            store, DATA, clients=2, choice=MovieChoice.UNIFORM, duration_s=1.0, seed=1, block=0,
            measured=True, target=Target.MYSQL,
        )  # fmt: skip
    assert store.delete_user.call_count == 2


# --- LostUpdateMeasurement --------------------------------------------------


def test_the_atomic_increment_loses_nothing_and_the_count_is_restored() -> None:
    counts = {MovieId(1): 42}
    store = MagicMock(spec=IProbedStore)
    store.movie_rating_count.side_effect = lambda movie: counts[movie]
    store.set_rating_count_unsafely.side_effect = counts.__setitem__
    store.increment_rating_count.side_effect = lambda movie: counts.__setitem__(
        movie, counts[movie] + 1
    )
    outcome = LostUpdateMeasurement(
        store, MovieId(1), target=Target.MYSQL, clients=4, increments=50
    ).run()
    assert outcome.expected == 200
    assert outcome.atomic_lost == 0
    assert counts[MovieId(1)] == 42


def test_clients_still_running_are_stopped_when_one_never_reports(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    context = MagicMock()
    context.Queue.return_value.get.side_effect = queue.Empty
    monkeypatch.setattr(ProcessClientExecution, "_context", staticmethod(lambda: context))
    jobs: list[ClientJobDto] = [MagicMock(duration_s=1.0), MagicMock(duration_s=1.0)]
    settings: Settings = MagicMock()

    with pytest.raises(queue.Empty):
        ProcessClientExecution(settings).run(MagicMock(), jobs, MagicMock(), lambda: None)

    process = context.Process.return_value
    assert process.terminate.call_count == len(jobs)
    assert process.join.call_count == len(jobs)
