from __future__ import annotations

from pydantic.dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class HealthCheckStatusDto:
    service: str
    healthy: bool
    detail: str
    latency_ms: float
