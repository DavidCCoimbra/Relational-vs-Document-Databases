from abc import ABC, abstractmethod
from typing import ClassVar

from adb.core.bench.Stopwatch import Stopwatch
from adb.infrastructure.health.HealthStatus import HealthStatus


class HealthCheck(ABC):
    service: ClassVar[str]

    @abstractmethod
    def probe(self) -> str:
        """Makes the minimal request to the service and returns a description (e.g. version)."""

    def run(self) -> HealthStatus:
        with Stopwatch() as sw:
            try:
                detail = self.probe()
                healthy = True
            except Exception as exc:  # noqa: BLE001 - any failure means the service is unhealthy
                detail = f"{type(exc).__name__}: {exc}"
                healthy = False
        return HealthStatus(self.service, healthy, detail, sw.elapsed_ms)
