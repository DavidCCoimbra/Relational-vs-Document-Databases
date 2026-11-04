from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.benchmark.concurrency.dtos.ClientOutcomeDto import ClientOutcomeDto


@dataclass(frozen=True, slots=True)
class ExecutionResultDto:
    outcomes: list[ClientOutcomeDto]
    wall_s: float
    database_usec: int | None
    client_cpus: int
    retried_counted_by_clients: bool
