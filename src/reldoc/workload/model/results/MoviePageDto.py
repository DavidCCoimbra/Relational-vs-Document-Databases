from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date

    from reldoc.workload.model.Ids import MovieId
    from reldoc.workload.model.results.CastMemberDto import CastMemberDto
    from reldoc.workload.model.results.PersonDto import PersonDto


@dataclass(frozen=True, slots=True)
class MoviePageDto:
    movie_id: MovieId
    title: str
    overview: str | None
    release_date: date | None
    poster_path: str | None
    genres: tuple[str, ...]
    main_cast: tuple[CastMemberDto, ...]
    directors: tuple[PersonDto, ...]
    rating_count: int
    average_rating: float | None
