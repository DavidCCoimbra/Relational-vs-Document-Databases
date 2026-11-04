from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TimedLoadDto:
    elapsed_ns: int
    client_cpu_s: float
    database_cpu_s: float | None
