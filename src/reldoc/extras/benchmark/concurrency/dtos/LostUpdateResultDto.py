from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.framework.core.config.enums.Target import Target


@dataclass(frozen=True, slots=True)
class LostUpdateResultDto:
    target: Target
    clients: int
    increments_per_client: int
    expected: int
    unsafe_lost: int
    atomic_lost: int
