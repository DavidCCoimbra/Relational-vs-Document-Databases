from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date

    from reldoc.workload.model.commands.dtos.CastCreditDto import CastCreditDto
    from reldoc.workload.model.commands.dtos.GenreDto import GenreDto
    from reldoc.workload.model.Ids import MovieId


@dataclass(frozen=True, slots=True)
class AddMovieCommand:
    movie_id: MovieId
    title: str
    original_language: str
    release_date: date
    genres: tuple[GenreDto, ...]
    cast: tuple[CastCreditDto, ...]
