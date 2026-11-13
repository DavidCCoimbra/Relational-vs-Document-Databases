from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.workload.concurrency.dtos.ContentionDto import ContentionDto
    from reldoc.workload.model.Ids import MovieId


class IStoreProbe(ABC):
    @abstractmethod
    def total_mismatches(self) -> int: ...

    @abstractmethod
    def contention(self) -> ContentionDto: ...

    @abstractmethod
    def movie_rating_count(self, movie_id: MovieId) -> int: ...

    @abstractmethod
    def set_rating_count_unsafely(self, movie_id: MovieId, value: int) -> None: ...

    @abstractmethod
    def increment_rating_count(self, movie_id: MovieId) -> None: ...

    @abstractmethod
    def delete_movie(self, movie_id: MovieId) -> None: ...

    @abstractmethod
    def connect(self) -> None: ...
