"""What the reads return: the same types for both databases (ADR 0019)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date, datetime

    from bda.workload.model.ids import MovieId, PersonId, UserId


@dataclass(frozen=True, slots=True)
class MovieSummary:
    movie_id: MovieId
    title: str
    release_date: date | None
    original_language: str | None
    rating_count: int
    average_rating: float | None


@dataclass(frozen=True, slots=True)
class YearActivity:
    year: int
    rating_count: int
    average_rating: float


@dataclass(frozen=True, slots=True)
class UserStats:
    user_id: UserId
    rating_count: int
    average_rating: float | None
    favorite_genres: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CastMember:
    person_id: PersonId
    name: str
    character: str
    order: int


@dataclass(frozen=True, slots=True)
class Person:
    person_id: PersonId
    name: str


@dataclass(frozen=True, slots=True)
class MoviePage:
    movie_id: MovieId
    title: str
    overview: str | None
    release_date: date | None
    poster_path: str | None
    genres: tuple[str, ...]
    main_cast: tuple[CastMember, ...]
    directors: tuple[Person, ...]
    rating_count: int
    average_rating: float | None


@dataclass(frozen=True, slots=True)
class RatedMovie:
    movie_id: MovieId
    title: str
    rating: float
    rated_at: datetime


@dataclass(frozen=True, slots=True)
class FilmographyEntry:
    movie_id: MovieId
    title: str
    credit: str
    """The character in the cast, or the job in the crew."""
    average_rating: float | None


def average(rating_sum: float, rating_count: int) -> float | None:
    """The average is always derived from the stored totals (ADR 0013)."""
    return rating_sum / rating_count if rating_count else None
