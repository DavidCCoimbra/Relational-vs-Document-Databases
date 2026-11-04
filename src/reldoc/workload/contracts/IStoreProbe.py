from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.workload.concurrency.dtos.ContentionDto import ContentionDto
    from reldoc.workload.model.Ids import MovieId


class IStoreProbe(ABC):
    """What tests and measurements need beyond the workload. Kept out of `IMovieStore` on purpose:
    the cache wraps that contract and must never see an unsafe write."""

    @abstractmethod
    def total_mismatches(self) -> int: ...

    @abstractmethod
    def contention(self) -> ContentionDto: ...

    @abstractmethod
    def movie_rating_count(self, movie_id: MovieId) -> int: ...

    @abstractmethod
    def set_rating_count_unsafely(self, movie_id: MovieId, value: int) -> None:
        """No transaction: wrong on purpose, to demonstrate the lost update."""

    @abstractmethod
    def increment_rating_count(self, movie_id: MovieId) -> None: ...

    @abstractmethod
    def delete_movie(self, movie_id: MovieId) -> None: ...

    @abstractmethod
    def connect(self) -> None:
        """Opens every connection the operations use, so none opens while measuring."""
