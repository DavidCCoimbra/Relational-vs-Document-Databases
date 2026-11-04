from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from prometheus_client import CollectorRegistry, Counter, Gauge

from reldoc.extras.benchmark.metrics.abstracts.PushedMetricsBase import PushedMetricsBase
from reldoc.framework.core.Project import Project
from reldoc.framework.etl.contracts.ILoadObserver import ILoadObserver

if TYPE_CHECKING:
    from reldoc.extras.benchmark.metrics.abstracts.PushedMetricsBase import Push

_P = Project.NAME


class PrometheusLoadObserver(PushedMetricsBase, ILoadObserver):
    JOB: ClassVar[str] = f"{_P}_load"

    def __init__(
        self, gateway: str, *, registry: CollectorRegistry | None = None, push: Push | None = None
    ) -> None:
        super().__init__(gateway, registry=registry, push=push)
        self._planned = Gauge(
            f"{_P}_load_rows_planned",
            "Rows each table will hold",
            ["target", "table"],
            registry=self._registry,
        )
        self._written = Counter(
            f"{_P}_load_rows_written",
            "Rows written so far",
            ["target", "table"],
            registry=self._registry,
        )

    @property
    @override
    def job(self) -> str:
        return self.JOB

    @classmethod
    def pushing(cls, gateway: str) -> PrometheusLoadObserver:
        observer = cls(gateway)
        observer.start()
        return observer

    @override
    def planned(self, target: str, table: str, rows: int) -> None:
        self._planned.labels(target, table).set(rows)
        self._written.labels(target, table)

    @override
    def written(self, target: str, table: str, rows: int) -> None:
        self._written.labels(target, table).inc(rows)
