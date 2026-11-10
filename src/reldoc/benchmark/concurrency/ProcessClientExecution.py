from __future__ import annotations

import logging
import multiprocessing
import time
from functools import cache
from threading import BrokenBarrierError
from typing import TYPE_CHECKING, ClassVar

from reldoc.benchmark.concurrency.dtos.ClientOutcomeDto import ClientOutcomeDto
from reldoc.benchmark.concurrency.dtos.ExecutionResultDto import ExecutionResultDto
from reldoc.benchmark.concurrency.SimulatedClient import SimulatedClient
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.benchmark.reporting.EnvironmentSnapshot import EnvironmentSnapshot
from reldoc.bootstrap.Bootstrap import Bootstrap

if TYPE_CHECKING:
    from multiprocessing.context import ForkServerContext, ForkServerProcess
    from multiprocessing.queues import Queue
    from multiprocessing.synchronize import Barrier as ProcessBarrier

    from reldoc.benchmark.concurrency.dtos.ClientJobDto import ClientJobDto
    from reldoc.benchmark.reporting.DatabaseCpuMeter import CpuMeter
    from reldoc.framework.core.config.Settings import Settings
    from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

logger = logging.getLogger(__name__)


class ProcessClientExecution:
    START_TIMEOUT_S: ClassVar[float] = 120.0

    def __init__(
        self, settings: Settings, improvements: StoreImprovementsDto | None = None
    ) -> None:
        self._settings = settings
        self._improvements = improvements

    def run(
        self,
        jobs: list[ClientJobDto],
        database_cpu: CpuMeter,
    ) -> ExecutionResultDto:
        processes, outcomes = self._start(jobs)
        cpu_start = database_cpu()
        timeout = max(job.duration_s for job in jobs) + self.START_TIMEOUT_S
        try:
            results = [outcomes.get(timeout=timeout) for _ in processes]
            cpu_end = database_cpu()
        except BaseException:
            for process in processes:
                process.terminate()
            raise
        finally:
            for process in processes:
                process.join()
        self._raise_failures(results)
        used = DatabaseCpuMeter.difference(cpu_start, cpu_end)
        return ExecutionResultDto(
            results, self._wall_s(results), used, len(EnvironmentSnapshot.client_cpus())
        )

    def _start(
        self, jobs: list[ClientJobDto]
    ) -> tuple[list[ForkServerProcess], Queue[ClientOutcomeDto]]:
        context = self._context()
        barrier = context.Barrier(len(jobs) + 1)
        outcomes: Queue[ClientOutcomeDto] = context.Queue()
        processes = [
            context.Process(
                target=ProcessClientExecution._client,
                args=(job, self._settings, self._improvements, barrier, outcomes),
            )
            for job in jobs
        ]
        for process in processes:
            process.start()
        try:
            barrier.wait(timeout=self.START_TIMEOUT_S)
        except BrokenBarrierError:
            logger.warning("a client failed before the start; collecting the reasons")
        return processes, outcomes

    @staticmethod
    def _raise_failures(results: list[ClientOutcomeDto]) -> None:
        failures = [result.failure for result in results if result.failure]
        if failures:
            msg = f"{len(failures)} of {len(results)} clients failed: {failures[0]}"
            raise RuntimeError(msg)

    @staticmethod
    def _wall_s(results: list[ClientOutcomeDto]) -> float:
        return (
            max(item.finished_ns for item in results) - min(item.started_ns for item in results)
        ) / 1e9

    @staticmethod
    def _client(
        job: ClientJobDto,
        settings: Settings,
        improvements: StoreImprovementsDto | None,
        barrier: ProcessBarrier,
        outcomes: Queue[ClientOutcomeDto],
    ) -> None:
        try:
            store = Bootstrap.create_store(job.target, settings, improvements)
        except Exception as exc:  # noqa: BLE001 - reported to the parent, which raises
            barrier.abort()
            outcomes.put(ProcessClientExecution._failed(exc))
            return
        try:
            store.connect()
            client = SimulatedClient(
                store,
                job.data,
                user_id=job.user_id,
                choice=job.choice,
                seed=job.seed,
                read_share=job.read_share,
            )
            barrier.wait(timeout=ProcessClientExecution.START_TIMEOUT_S)
            deadline = time.monotonic() + job.duration_s
            cpu_start, started = time.process_time(), time.perf_counter_ns()
            client.run(lambda: time.monotonic() >= deadline)
            finished, cpu = time.perf_counter_ns(), time.process_time() - cpu_start
            retried = store.contention().retried_transactions
            outcomes.put(
                ClientOutcomeDto(client.samples, client.errors, retried, started, finished, cpu)
            )
        except BaseException as exc:  # noqa: BLE001 - reported to the parent, which raises
            barrier.abort()
            outcomes.put(ProcessClientExecution._failed(exc))
        finally:
            store.close()

    @staticmethod
    def _failed(exc: BaseException) -> ClientOutcomeDto:
        return ClientOutcomeDto([], 0, 0, 0, 0, 0.0, f"{type(exc).__name__}: {exc}")

    @staticmethod
    @cache
    def _context() -> ForkServerContext:
        """Forked from a clean server with this module already imported; not plain fork: the
        parent has driver threads, and forking them is unsafe."""
        context = multiprocessing.get_context("forkserver")
        context.set_forkserver_preload([__name__])
        return context
