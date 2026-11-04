from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.workload.model.Ids import UserId


@dataclass(frozen=True, slots=True)
class UserStatsDto:
    user_id: UserId
    rating_count: int
    average_rating: float | None
    favorite_genres: tuple[str, ...]
