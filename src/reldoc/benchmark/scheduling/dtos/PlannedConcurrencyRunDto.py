from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.benchmark.concurrency.enums.MovieChoice import MovieChoice
    from reldoc.framework.core.config.enums.Target import Target


@dataclass(frozen=True, slots=True)
class PlannedConcurrencyRunDto:
    block: int
    target: Target
    clients: int
    choice: MovieChoice
    measured: bool
    seed: int
