"""What a search asks for."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from bda.core.errors import InvalidValueError

MIN_YEAR = 1
MAX_YEAR = 9998


class MovieSort(StrEnum):
    RELEASE_DATE = "release_date"
    AVERAGE_RATING = "average_rating"


@dataclass(frozen=True, slots=True)
class MovieSearch:
    """R1 and R2. Every filter is optional."""

    genre: str | None = None
    year: int | None = None
    language: str | None = None
    sort: MovieSort = MovieSort.RELEASE_DATE
    limit: int = 20

    def __post_init__(self) -> None:
        if self.limit < 1:
            msg = f"limit must be at least 1, got {self.limit}"
            raise InvalidValueError(msg)
        if self.year is not None and not MIN_YEAR <= self.year <= MAX_YEAR:
            msg = f"year out of range: {self.year}"
            raise InvalidValueError(msg)
