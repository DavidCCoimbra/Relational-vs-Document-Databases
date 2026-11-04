from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class IngestionSampleDto:
    block: int
    workers: int
    target: str
    position: int
    measured: bool
    elapsed_ns: int
    client_cpu_s: float = 0.0
    database_cpu_s: float | None = None
