from __future__ import annotations

import contextlib
from dataclasses import replace
from typing import TYPE_CHECKING, ClassVar

from reldoc.benchmark.concurrency.dtos.ClientJobDto import ClientJobDto
from reldoc.benchmark.concurrency.dtos.ConcurrencyResultDto import ConcurrencyResultDto
from reldoc.benchmark.concurrency.SimulatedClient import SimulatedClient
from reldoc.benchmark.measurement.LatencyStats import LatencyStats
from reldoc.benchmark.metrics.NullRunObserver import NullRunObserver
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.workload.concurrency.dtos.ContentionDto import ContentionDto
from reldoc.workload.errors.NotFoundError import NotFoundError
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import UserId

if TYPE_CHECKING:
    from reldoc.benchmark.concurrency.contracts.IClientExecution import IClientExecution
    from reldoc.benchmark.concurrency.dtos.WorkloadDataDto import WorkloadDataDto
    from reldoc.benchmark.concurrency.enums.MovieChoice import MovieChoice
    from reldoc.benchmark.metrics.contracts.IRunObserver import IRunObserver
    from reldoc.benchmark.reporting.DatabaseCpuMeter import CpuMeter
    from reldoc.framework.core.config.enums.Target import Target
    from reldoc.workload.contracts.IProbedStore import IProbedStore


class ClientRunner:
    RESERVED_USER_BASE: ClassVar[int] = 9_100_000
    RESERVED_LOCATION: ClassVar[GeoPoint] = GeoPoint(0.0, 0.0)

    def __init__(
        self,
        execution: IClientExecution,
        *,
        observer: IRunObserver | None = None,
        database_cpu: CpuMeter | None = None,
    ) -> None:
        self._execution = execution
        self._observer = observer or NullRunObserver()
        self._database_cpu = database_cpu or DatabaseCpuMeter.unknown

    def run(  # noqa: PLR0913 - the parameters of a run, all keyword-only
        self,
        store: IProbedStore,
        data: WorkloadDataDto,
        *,
        clients: int,
        choice: MovieChoice,
        duration_s: float,
        seed: int,
        block: int,
        measured: bool,
        target: Target,
        read_share: float = SimulatedClient.READ_SHARE,
    ) -> ConcurrencyResultDto:
        users = [UserId(self.RESERVED_USER_BASE + index) for index in range(clients)]
        created: list[UserId] = []
        for user in users:
            with contextlib.suppress(NotFoundError):
                store.delete_user(user)
        try:
            for user in users:
                store.add_user(user, self.RESERVED_LOCATION)
                created.append(user)
            jobs = [
                ClientJobDto(target, user, seed + index, choice, duration_s, read_share, data)
                for index, user in enumerate(users)
            ]
            before = store.contention()
            self._observer.run_started(target, choice.value, clients)
            execution = self._execution.run(store, jobs, self._observer, self._database_cpu)
            contention = ContentionDto.between(before, store.contention())
            if execution.retried_counted_by_clients:
                retried = sum(item.retried for item in execution.outcomes)
                contention = replace(contention, retried_transactions=retried)
            self._observer.transactions_retried(target, contention.retried_transactions)
        finally:
            self._observer.run_finished(target, choice.value)
            for user in created:
                store.delete_user(user)
        samples = [sample for outcome in execution.outcomes for sample in outcome.samples]
        wall = execution.wall_s
        errors = sum(outcome.errors for outcome in execution.outcomes)
        succeeded = len(samples) - errors
        return ConcurrencyResultDto(
            target=target,
            clients=clients,
            choice=choice.value,
            block=block,
            measured=measured,
            duration_s=wall,
            operations=succeeded,
            operations_per_s=succeeded / wall,
            errors=errors,
            contention=contention,
            client_cpu_cores=sum(outcome.cpu_s for outcome in execution.outcomes) / wall,
            client_cpus=execution.client_cpus,
            database_cpu_cores=(
                None if execution.database_usec is None else execution.database_usec / 1e6 / wall
            ),
            total_mismatches=store.total_mismatches(),
            by_kind=LatencyStats.by_kind(samples),
        )
