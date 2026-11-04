from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from reldoc.framework.core.bench.Stopwatch import Stopwatch
from reldoc.framework.infrastructure.health.dtos.HealthCheckStatusDto import HealthCheckStatusDto


class HealthCheckBase(ABC):
    service: ClassVar[str]
    failures: ClassVar[tuple[type[Exception], ...]]
    """What means "the service is down". Anything else is a bug and is raised, not hidden."""

    @abstractmethod
    def probe(self) -> str: ...

    def run(self) -> HealthCheckStatusDto:
        with Stopwatch() as sw:
            try:
                detail = self.probe()
                healthy = True
            except self.failures as exc:
                detail = f"{type(exc).__name__}: {exc}"
                healthy = False
        return HealthCheckStatusDto(self.service, healthy, detail, sw.elapsed_ms)
