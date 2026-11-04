from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from reldoc.workload.errors.InvalidValueError import InvalidValueError
from reldoc.workload.model.queries.enums.MovieSort import MovieSort


@dataclass(frozen=True, slots=True)
class MovieSearchQuery:
    MIN_YEAR: ClassVar[int] = 1
    MAX_YEAR: ClassVar[int] = 9998

    genre: str | None = None
    year: int | None = None
    language: str | None = None
    sort: MovieSort = MovieSort.RELEASE_DATE
    limit: int = 20

    def __post_init__(self) -> None:
        if self.limit < 1:
            msg = f"limit must be at least 1, got {self.limit}"
            raise InvalidValueError(msg)
        if self.year is not None and not self.MIN_YEAR <= self.year <= self.MAX_YEAR:
            msg = f"year out of range: {self.year}"
            raise InvalidValueError(msg)
