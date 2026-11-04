"""What the writes receive: the same types for both databases (ADR 0019)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC
from typing import TYPE_CHECKING

from bda.core.errors import InvalidValueError

if TYPE_CHECKING:
    from datetime import date, datetime

    from bda.workload.model.ids import GenreId, MovieId, PersonId, UserId


MIN_RATING = 0.5
MAX_RATING = 5.0


@dataclass(frozen=True, slots=True)
class Rating:
    """Between 0.5 and 5, in steps of 0.5. The same rule as the schemas of both databases.

    Checked when it is created, so an invalid value fails the same way in both and reaches neither.
    """

    value: float

    def __post_init__(self) -> None:
        if not MIN_RATING <= self.value <= MAX_RATING or (self.value * 2) % 1:
            msg = f"invalid rating: {self.value}"
            raise InvalidValueError(msg)


@dataclass(frozen=True, slots=True)
class NewRating:
    user_id: UserId
    movie_id: MovieId
    score: Rating
    rated_at: datetime

    @property
    def stored_at(self) -> datetime:
        """In UTC with whole seconds, because that is the precision of the MySQL column."""
        return self.rated_at.astimezone(UTC).replace(microsecond=0)


@dataclass(frozen=True, slots=True)
class Genre:
    genre_id: GenreId
    name: str


@dataclass(frozen=True, slots=True)
class NewCastCredit:
    credit_id: str
    person_id: PersonId
    character: str
    order: int


@dataclass(frozen=True, slots=True)
class NewMovie:
    """W4. IDs come from the workload and are the same in both databases (ADR 0012)."""

    movie_id: MovieId
    title: str
    original_language: str
    release_date: date
    genres: tuple[Genre, ...]
    cast: tuple[NewCastCredit, ...]
