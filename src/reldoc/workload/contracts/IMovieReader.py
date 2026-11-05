from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.workload.model.Ids import MovieId, PersonId, UserId
    from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
    from reldoc.workload.model.queries.NearbyGenresQuery import NearbyGenresQuery
    from reldoc.workload.model.queries.NearbyPairsQuery import NearbyPairsQuery
    from reldoc.workload.model.results.FilmographyEntryDto import FilmographyEntryDto
    from reldoc.workload.model.results.MoviePageDto import MoviePageDto
    from reldoc.workload.model.results.MovieSummaryDto import MovieSummaryDto
    from reldoc.workload.model.results.NearbyGenreDto import NearbyGenreDto
    from reldoc.workload.model.results.NearbyPairDto import NearbyPairDto
    from reldoc.workload.model.results.RatedMovieDto import RatedMovieDto
    from reldoc.workload.model.results.UserStatsDto import UserStatsDto
    from reldoc.workload.model.results.YearActivityDto import YearActivityDto


class IMovieReader(ABC):
    """R1 to R10. Results must be the same in both databases, order included: ties break by id."""

    @abstractmethod
    def search_movies(self, search: MovieSearchQuery) -> list[MovieSummaryDto]: ...

    @abstractmethod
    def top_movies_by_genre(
        self, genre: str, *, min_ratings: int, limit: int
    ) -> list[MovieSummaryDto]: ...

    @abstractmethod
    def ratings_per_year(self) -> list[YearActivityDto]: ...

    @abstractmethod
    def user_stats(self, user_id: UserId, *, top_genres: int) -> UserStatsDto: ...

    @abstractmethod
    def movie_page(self, movie_id: MovieId) -> MoviePageDto: ...

    @abstractmethod
    def user_history(self, user_id: UserId, *, limit: int) -> list[RatedMovieDto]: ...

    @abstractmethod
    def filmography(self, person_id: PersonId) -> list[FilmographyEntryDto]: ...

    @abstractmethod
    def nearby_genres(self, query: NearbyGenresQuery) -> list[NearbyGenreDto]: ...

    @abstractmethod
    def nearby_pairs(self, query: NearbyPairsQuery) -> list[NearbyPairDto]:
        """R10: the director and lead actor pairs, by genre, best rated by users near a point."""
