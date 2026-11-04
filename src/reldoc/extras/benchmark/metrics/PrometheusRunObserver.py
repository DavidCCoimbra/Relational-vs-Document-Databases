from __future__ import annotations

from typing import ClassVar, override

from prometheus_client import (
    REGISTRY,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    start_http_server,
)

from reldoc.benchmark.metrics.contracts.IRunObserver import IRunObserver
from reldoc.framework.core.Project import Project

_P = Project.NAME


class PrometheusRunObserver(IRunObserver):
    PORT: ClassVar[int] = 9100
    LATENCY_BUCKETS: ClassVar[tuple[float, ...]] = (
        0.0005, 0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10,
    )  # fmt: skip

    def __init__(self, registry: CollectorRegistry = REGISTRY) -> None:
        self._clients = Gauge(
            f"{_P}_run_clients",
            "Clients running, 0 when idle",
            ["target", "choice"],
            registry=registry,
        )
        self._operations = Counter(
            f"{_P}_operations", "Operations that ended", ["target", "kind"], registry=registry
        )
        self._errors = Counter(
            f"{_P}_operation_errors", "Operations that failed", ["target"], registry=registry
        )
        self._latency = Histogram(
            f"{_P}_operation_seconds",
            "Latency seen by the client",
            ["target", "kind"],
            buckets=self.LATENCY_BUCKETS,
            registry=registry,
        )
        self._retried = Counter(
            f"{_P}_retried_transactions", "Transactions retried", ["target"], registry=registry
        )

    @classmethod
    def serving(cls, port: int | None = None) -> PrometheusRunObserver:
        start_http_server(port or cls.PORT)
        return cls()

    @override
    def run_started(self, target: str, choice: str, clients: int) -> None:
        self._clients.labels(target, choice).set(clients)
        self._errors.labels(target)  # shows 0 failures rather than no data

    @override
    def run_finished(self, target: str, choice: str) -> None:
        self._clients.labels(target, choice).set(0)

    @override
    def operation(self, target: str, kind: str, seconds: float, *, failed: bool) -> None:
        self._operations.labels(target, kind).inc()
        self._latency.labels(target, kind).observe(seconds)
        if failed:
            self._errors.labels(target).inc()

    @override
    def transactions_retried(self, target: str, count: int) -> None:
        self._retried.labels(target).inc(count)
