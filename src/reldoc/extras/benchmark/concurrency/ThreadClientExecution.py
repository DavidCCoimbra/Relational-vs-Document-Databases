from __future__ import annotations

import time
from dataclasses import replace
from threading import Barrier, Thread
from typing import TYPE_CHECKING, override

from reldoc.benchmark.concurrency.contracts.IClientExecution import IClientExecution
from reldoc.benchmark.concurrency.dtos.ClientOutcomeDto import ClientOutcomeDto
from reldoc.benchmark.concurrency.dtos.ExecutionResultDto import ExecutionResultDto
from reldoc.benchmark.concurrency.SimulatedClient import SimulatedClient

if TYPE_CHECKING:
    from reldoc.benchmark.concurrency.dtos.ClientJobDto import ClientJobDto
    from reldoc.benchmark.metrics.contracts.IRunObserver import IRunObserver
    from reldoc.benchmark.reporting.DatabaseCpuMeter import CpuMeter
    from reldoc.workload.contracts.IProbedStore import IProbedStore


class ThreadClientExecution(IClientExecution):
    @override
    def run(
        self,
        store: IProbedStore,
        jobs: list[ClientJobDto],
        observer: IRunObserver,
        database_cpu: CpuMeter,
    ) -> ExecutionResultDto:
        clients = [
            SimulatedClient(
                store,
                job.data,
                user_id=job.user_id,
                choice=job.choice,
                seed=job.seed,
                target=job.target,
                read_share=job.read_share,
                observer=observer,
            )
            for job in jobs
        ]
        barrier = Barrier(len(clients) + 1)
        end_at = [0.0]

        def finished() -> bool:
            return time.monotonic() >= end_at[0]

        def body(client: SimulatedClient) -> None:
            barrier.wait()
            client.run(finished)

        threads = [Thread(target=body, args=(client,)) for client in clients]
        for thread in threads:
            thread.start()
        end_at[0] = time.monotonic() + jobs[0].duration_s
        cpu_start, wall_start, database_start = (
            time.process_time(),
            time.perf_counter(),
            database_cpu(),
        )
        barrier.wait()
        for thread in threads:
            thread.join()
        wall, client_cpu = time.perf_counter() - wall_start, time.process_time() - cpu_start
        database_end = database_cpu()
        outcomes = [
            ClientOutcomeDto(client.samples, client.errors, 0, 0, 0, 0.0) for client in clients
        ]
        outcomes[0] = replace(outcomes[0], cpu_s=client_cpu)
        used = (
            None
            if database_start is None or database_end is None
            else database_end - database_start
        )
        return ExecutionResultDto(outcomes, wall, used, 1, retried_counted_by_clients=False)
