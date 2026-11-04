from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date

    from reldoc.workload.model.Ids import MovieId


@dataclass(frozen=True, slots=True)
class MovieSummaryDto:
    movie_id: MovieId
    title: str
    release_date: date | None
    original_language: str | None
    rating_count: int
    average_rating: float | None
