from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.benchmark.measurement.dtos.SampleDto import SampleDto


@dataclass(frozen=True, slots=True)
class ClientOutcomeDto:
    samples: list[SampleDto]
    errors: int
    retried: int
    started_ns: int
    finished_ns: int
    cpu_s: float
    failure: str | None = None
