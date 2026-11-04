from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.workload.model.Ids import MovieId, PersonId, UserId


@dataclass(frozen=True, slots=True)
class WorkloadDataDto:
    movies: tuple[MovieId, ...]
    popular_movies: tuple[MovieId, ...]
    users: tuple[UserId, ...]
    people: tuple[PersonId, ...]
