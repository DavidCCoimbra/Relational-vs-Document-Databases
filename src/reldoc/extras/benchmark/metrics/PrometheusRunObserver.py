from __future__ import annotations

import logging
import threading
from typing import TYPE_CHECKING, ClassVar, Self, override

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, push_to_gateway

from reldoc.benchmark.metrics.contracts.IRunObserver import IRunObserver
from reldoc.framework.core.Project import Project

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import TracebackType

_P = Project.NAME

logger = logging.getLogger(__name__)


class PrometheusRunObserver(IRunObserver):
    GATEWAY: ClassVar[str] = "pushgateway:9091"
    JOB: ClassVar[str] = f"{_P}_bench"
    PUSH_EVERY_S: ClassVar[float] = 1.0
    LATENCY_BUCKETS: ClassVar[tuple[float, ...]] = (
        0.0005, 0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10,
    )  # fmt: skip

    def __init__(
        self,
        registry: CollectorRegistry | None = None,
        push: Callable[[CollectorRegistry], None] | None = None,
    ) -> None:
        self._registry = registry or CollectorRegistry()
        self._push = push or self._push_to_gateway
        self._stop = threading.Event()
        self._pusher: threading.Thread | None = None
        self._unreachable = False
        self._clients = Gauge(
            f"{_P}_run_clients",
            "Clients running, 0 when idle",
            ["target", "choice"],
            registry=self._registry,
        )
        self._operations = Counter(
            f"{_P}_operations", "Operations that ended", ["target", "kind"], registry=self._registry
        )
        self._errors = Counter(
            f"{_P}_operation_errors", "Operations that failed", ["target"], registry=self._registry
        )
        self._latency = Histogram(
            f"{_P}_operation_seconds",
            "Latency seen by the client",
            ["target", "kind"],
            buckets=self.LATENCY_BUCKETS,
            registry=self._registry,
        )
        self._last = Gauge(
            f"{_P}_last_call_seconds",
            "Latency of the latest call of each operation",
            ["target", "kind"],
            registry=self._registry,
        )
        self._retried = Counter(
            f"{_P}_retried_transactions",
            "Transactions retried",
            ["target"],
            registry=self._registry,
        )

    @classmethod
    def pushing(cls) -> PrometheusRunObserver:
        observer = cls()
        observer._pusher = threading.Thread(target=observer._push_until_stopped, daemon=True)
        observer._pusher.start()
        return observer

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._stop.set()
        if self._pusher is not None:
            self._pusher.join()
        self._push_once()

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
        self._last.labels(target, kind).set(seconds)
        if failed:
            self._errors.labels(target).inc()

    @override
    def transactions_retried(self, target: str, count: int) -> None:
        self._retried.labels(target).inc(count)

    def _push_until_stopped(self) -> None:
        while not self._stop.wait(self.PUSH_EVERY_S):
            self._push_once()

    def _push_once(self) -> None:
        try:
            self._push(self._registry)
        except OSError:
            if not self._unreachable:
                logger.warning(
                    "the Pushgateway at %s does not answer: start it with make up-obs", self.GATEWAY
                )
            self._unreachable = True

    @classmethod
    def _push_to_gateway(cls, registry: CollectorRegistry) -> None:
        push_to_gateway(cls.GATEWAY, job=cls.JOB, registry=registry)
