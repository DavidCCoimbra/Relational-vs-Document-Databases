from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.workload.model.Ids import MovieId


@dataclass(frozen=True, slots=True)
class FilmographyEntryDto:
    movie_id: MovieId
    title: str
    credit: str
    average_rating: float | None
