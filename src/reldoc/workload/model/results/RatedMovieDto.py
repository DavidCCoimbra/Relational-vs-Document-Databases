from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime

    from reldoc.workload.model.Ids import MovieId


@dataclass(frozen=True, slots=True)
class RatedMovieDto:
    movie_id: MovieId
    title: str
    rating: float
    rated_at: datetime
