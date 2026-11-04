from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram

from reldoc.benchmark.metrics.contracts.IRunObserver import IRunObserver
from reldoc.extras.benchmark.metrics.abstracts.PushedMetricsBase import PushedMetricsBase
from reldoc.framework.core.Project import Project

if TYPE_CHECKING:
    from reldoc.extras.benchmark.metrics.abstracts.PushedMetricsBase import Push

_P = Project.NAME


class PrometheusRunObserver(PushedMetricsBase, IRunObserver):
    JOB: ClassVar[str] = f"{_P}_bench"
    LATENCY_BUCKETS: ClassVar[tuple[float, ...]] = (
        0.0005, 0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10,
    )  # fmt: skip

    def __init__(
        self,
        gateway: str,
        *,
        state: str = "baseline",
        registry: CollectorRegistry | None = None,
        push: Push | None = None,
    ) -> None:
        super().__init__(gateway, grouping={"state": state}, registry=registry, push=push)
        r = self._registry
        self._clients = Gauge(
            f"{_P}_run_clients", "Clients running, 0 when idle", ["target", "choice"], registry=r
        )
        self._operations = Counter(
            f"{_P}_operations", "Operations that ended", ["target", "kind"], registry=r
        )
        self._errors = Counter(
            f"{_P}_operation_errors", "Operations that failed", ["target"], registry=r
        )
        self._latency = Histogram(
            f"{_P}_operation_seconds",
            "Latency seen by the client",
            ["target", "kind"],
            buckets=self.LATENCY_BUCKETS,
            registry=r,
        )
        self._last = Gauge(
            f"{_P}_last_call_seconds",
            "Latency of the latest call of each operation",
            ["target", "kind"],
            registry=r,
        )
        self._retried = Counter(
            f"{_P}_retried_transactions", "Transactions retried", ["target"], registry=r
        )
        self._done = Gauge(f"{_P}_progress_done", "Runs done in this phase", ["phase"], registry=r)
        self._total = Gauge(f"{_P}_progress_total", "Runs in this phase", ["phase"], registry=r)
        self._read = Gauge(
            f"{_P}_rows_read",
            "Rows or documents the engine read for the latest call",
            ["target", "kind"],
            registry=r,
        )
        self._returned = Gauge(
            f"{_P}_rows_returned",
            "Rows or documents the latest call returned",
            ["target", "kind"],
            registry=r,
        )

    @property
    @override
    def job(self) -> str:
        return self.JOB

    @classmethod
    def pushing(cls, gateway: str, *, state: str = "baseline") -> PrometheusRunObserver:
        observer = cls(gateway, state=state)
        observer.start()
        return observer

    @override
    def run_started(self, target: str, choice: str, clients: int) -> None:
        self._clients.labels(target, choice).set(clients)
        self._errors.labels(target)  # shows 0 failures rather than no data
        self._retried.labels(target)

    @override
    def run_finished(self, target: str, choice: str) -> None:
        self._clients.labels(target, choice).set(0)

    @override
    def operation(self, target: str, kind: str, seconds: float, *, failed: bool) -> None:
        self._operations.labels(target, kind).inc()
        self._latency.labels(target, kind).observe(seconds)
        self._last.labels(target, kind).set(seconds)
        if failed:
            self._errors.labels(target).inc()

    @override
    def transactions_retried(self, target: str, count: int) -> None:
        self._retried.labels(target).inc(count)

    @override
    def progress(self, phase: str, done: int, total: int) -> None:
        self._done.clear()
        self._total.clear()
        self._done.labels(phase).set(done)
        self._total.labels(phase).set(total)

    @override
    def work(self, target: str, kind: str, *, read: int | None, returned: int | None) -> None:
        if read is not None:
            self._read.labels(target, kind).set(read)
        if returned is not None:
            self._returned.labels(target, kind).set(returned)
