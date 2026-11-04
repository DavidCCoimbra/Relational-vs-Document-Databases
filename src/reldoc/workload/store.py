"""The port: one operation per item of the workload (ADRs 0007, 0011 and 0014).

The benchmark and the tests only know this class, so the same code runs against both databases.
Results must be the same in both, including their order: ties are broken by ID.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from bda.workload.model import (
        FilmographyEntry,
        MovieId,
        MoviePage,
        MovieSearch,
        MovieSummary,
        NewMovie,
        NewRating,
        PersonId,
        RatedMovie,
        Rating,
        UserId,
        UserStats,
        YearActivity,
    )


class MovieStore(ABC):
    @abstractmethod
    def search_movies(self, search: MovieSearch) -> list[MovieSummary]:
        """R1 and R2: filter, project and sort."""

    @abstractmethod
    def top_movies_by_genre(
        self, genre: str, *, min_ratings: int, limit: int
    ) -> list[MovieSummary]:
        """R3: best rated movies in a genre, with a minimum number of ratings."""

    @abstractmethod
    def ratings_per_year(self) -> list[YearActivity]:
        """R4: number of ratings and average per year."""

    @abstractmethod
    def user_stats(self, user_id: UserId, *, top_genres: int) -> UserStats:
        """R5: totals and favorite genres of a user."""

    @abstractmethod
    def movie_page(self, movie_id: MovieId) -> MoviePage:
        """R6: metadata, genres, main cast, directors and average."""

    @abstractmethod
    def user_history(self, user_id: UserId, *, limit: int) -> list[RatedMovie]:
        """R7: a user's ratings with the movie title, most recent first."""

    @abstractmethod
    def filmography(self, person_id: PersonId) -> list[FilmographyEntry]:
        """R8: a person's credits with the average of each movie."""

    @abstractmethod
    def add_user(self, user_id: UserId) -> None:
        """Create a user with no ratings."""

    @abstractmethod
    def rate_movie(self, rating: NewRating) -> None:
        """W1: insert the rating and update both totals, all or nothing."""

    @abstractmethod
    def update_rating(self, user_id: UserId, movie_id: MovieId, rating: Rating) -> None:
        """W2: change a rating and adjust both totals, all or nothing."""

    @abstractmethod
    def delete_rating(self, user_id: UserId, movie_id: MovieId) -> None:
        """W3: delete a rating and adjust both totals, all or nothing."""

    @abstractmethod
    def delete_user(self, user_id: UserId) -> None:
        """W3: delete a user and their ratings, and adjust the movie totals, all or nothing."""

    @abstractmethod
    def add_movie(self, movie: NewMovie) -> None:
        """W4: insert a movie with its genres and cast, all or nothing."""

    @abstractmethod
    def close(self) -> None: ...
