from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.workload.contracts.IProbedStore import IProbedStore

if TYPE_CHECKING:
    from reldoc.workload.concurrency.dtos.ContentionDto import ContentionDto
    from reldoc.workload.contracts.IMovieReader import IMovieReader
    from reldoc.workload.contracts.IMovieWriter import IMovieWriter
    from reldoc.workload.contracts.IStoreProbe import IStoreProbe
    from reldoc.workload.model.commands.AddMovieCommand import AddMovieCommand
    from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
    from reldoc.workload.model.GeoPoint import GeoPoint
    from reldoc.workload.model.Ids import MovieId, PersonId, UserId
    from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
    from reldoc.workload.model.queries.NearbyGenresQuery import NearbyGenresQuery
    from reldoc.workload.model.queries.NearbyPairsQuery import NearbyPairsQuery
    from reldoc.workload.model.Rating import Rating
    from reldoc.workload.model.results.FilmographyEntryDto import FilmographyEntryDto
    from reldoc.workload.model.results.MoviePageDto import MoviePageDto
    from reldoc.workload.model.results.MovieSummaryDto import MovieSummaryDto
    from reldoc.workload.model.results.NearbyGenreDto import NearbyGenreDto
    from reldoc.workload.model.results.NearbyPairDto import NearbyPairDto
    from reldoc.workload.model.results.RatedMovieDto import RatedMovieDto
    from reldoc.workload.model.results.UserStatsDto import UserStatsDto
    from reldoc.workload.model.results.YearActivityDto import YearActivityDto


class ComposedStoreBase(IProbedStore):
    def __init__(self, reader: IMovieReader, writer: IMovieWriter, probe: IStoreProbe) -> None:
        self._reader = reader
        self._writer = writer
        self._probe = probe

    @override
    def search_movies(self, search: MovieSearchQuery) -> list[MovieSummaryDto]:
        return self._reader.search_movies(search)

    @override
    def top_movies_by_genre(
        self, genre: str, *, min_ratings: int, limit: int
    ) -> list[MovieSummaryDto]:
        return self._reader.top_movies_by_genre(genre, min_ratings=min_ratings, limit=limit)

    @override
    def ratings_per_year(self) -> list[YearActivityDto]:
        return self._reader.ratings_per_year()

    @override
    def user_stats(self, user_id: UserId, *, top_genres: int) -> UserStatsDto:
        return self._reader.user_stats(user_id, top_genres=top_genres)

    @override
    def movie_page(self, movie_id: MovieId) -> MoviePageDto:
        return self._reader.movie_page(movie_id)

    @override
    def user_history(self, user_id: UserId, *, limit: int) -> list[RatedMovieDto]:
        return self._reader.user_history(user_id, limit=limit)

    @override
    def filmography(self, person_id: PersonId) -> list[FilmographyEntryDto]:
        return self._reader.filmography(person_id)

    @override
    def nearby_genres(self, query: NearbyGenresQuery) -> list[NearbyGenreDto]:
        return self._reader.nearby_genres(query)

    @override
    def nearby_pairs(self, query: NearbyPairsQuery) -> list[NearbyPairDto]:
        return self._reader.nearby_pairs(query)

    @override
    def add_user(self, user_id: UserId, location: GeoPoint) -> None:
        self._writer.add_user(user_id, location)

    @override
    def rate_movie(self, command: RateMovieCommand) -> None:
        self._writer.rate_movie(command)

    @override
    def update_rating(self, user_id: UserId, movie_id: MovieId, rating: Rating) -> None:
        self._writer.update_rating(user_id, movie_id, rating)

    @override
    def delete_rating(self, user_id: UserId, movie_id: MovieId) -> None:
        self._writer.delete_rating(user_id, movie_id)

    @override
    def delete_user(self, user_id: UserId) -> None:
        self._writer.delete_user(user_id)

    @override
    def add_movie(self, command: AddMovieCommand) -> None:
        self._writer.add_movie(command)

    @override
    def total_mismatches(self) -> int:
        return self._probe.total_mismatches()

    @override
    def contention(self) -> ContentionDto:
        return self._probe.contention()

    @override
    def movie_rating_count(self, movie_id: MovieId) -> int:
        return self._probe.movie_rating_count(movie_id)

    @override
    def set_rating_count_unsafely(self, movie_id: MovieId, value: int) -> None:
        self._probe.set_rating_count_unsafely(movie_id, value)

    @override
    def increment_rating_count(self, movie_id: MovieId) -> None:
        self._probe.increment_rating_count(movie_id)

    @override
    def delete_movie(self, movie_id: MovieId) -> None:
        self._probe.delete_movie(movie_id)

    @override
    def connect(self) -> None:
        self._probe.connect()
