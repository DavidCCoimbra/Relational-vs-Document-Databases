from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.benchmark.concurrency.dtos.ConcurrencyResultDto import ConcurrencyResultDto
    from reldoc.benchmark.states.State import State


@dataclass(frozen=True, slots=True)
class StateRunDto:
    state: State
    result: ConcurrencyResultDto
