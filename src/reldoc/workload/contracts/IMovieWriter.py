from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.workload.model.commands.AddMovieCommand import AddMovieCommand
    from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
    from reldoc.workload.model.GeoPoint import GeoPoint
    from reldoc.workload.model.Ids import MovieId, UserId
    from reldoc.workload.model.Rating import Rating


class IMovieWriter(ABC):
    """W1 to W4. Each write is one transaction: the rating and both totals change, or nothing."""

    @abstractmethod
    def add_user(self, user_id: UserId, location: GeoPoint) -> None: ...

    @abstractmethod
    def rate_movie(self, command: RateMovieCommand) -> None: ...

    @abstractmethod
    def update_rating(self, user_id: UserId, movie_id: MovieId, rating: Rating) -> None: ...

    @abstractmethod
    def delete_rating(self, user_id: UserId, movie_id: MovieId) -> None: ...

    @abstractmethod
    def delete_user(self, user_id: UserId) -> None: ...

    @abstractmethod
    def add_movie(self, command: AddMovieCommand) -> None: ...
