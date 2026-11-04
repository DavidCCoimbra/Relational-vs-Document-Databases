from __future__ import annotations

from typing import TYPE_CHECKING, override

from prometheus_client import Gauge

from reldoc.extras.benchmark.metrics.abstracts.PushedMetricsBase import PushedMetricsBase
from reldoc.framework.core.Project import Project

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

_P = Project.NAME


class GaugePush(PushedMetricsBase):
    def __init__(
        self,
        gateway: str,
        name: str,
        documentation: str,
        labels: Sequence[str],
        *,
        grouping: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(gateway, grouping=grouping)
        self._name = name
        self._gauge = Gauge(f"{_P}_{name}", documentation, labels, registry=self.registry)

    @property
    @override
    def job(self) -> str:
        return f"{_P}_{self._name}"

    def send(self, values: Mapping[tuple[str, ...], float]) -> None:
        for key, value in values.items():
            self._gauge.labels(*key).set(value)
        self.push_once()
