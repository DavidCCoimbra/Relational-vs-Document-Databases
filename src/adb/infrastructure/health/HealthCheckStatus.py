from pydantic.dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class HealthCheckStatus:
    service: str
    healthy: bool
    detail: str
    latency_ms: float
