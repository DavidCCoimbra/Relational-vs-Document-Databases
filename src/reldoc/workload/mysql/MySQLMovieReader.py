from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from reldoc.workload.contracts.IMovieReader import IMovieReader
from reldoc.workload.errors.NotFoundError import NotFoundError
from reldoc.workload.mysql.MySQLQueries import MySQLQueries
from reldoc.workload.mysql.MySQLRowMapper import MySQLRowMapper

if TYPE_CHECKING:
    from collections.abc import Callable

    from sqlalchemy import TextClause
    from sqlalchemy.engine import Engine

    from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto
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
    from reldoc.workload.mysql.MySQLRowMapper import Row


class MySQLMovieReader(IMovieReader):
    def __init__(self, read_engine: Engine, improvements: StoreImprovementsDto) -> None:
        self._engine = read_engine
        self._improvements = improvements

    @override
    def search_movies(self, search: MovieSearchQuery) -> list[MovieSummaryDto]:
        statement = MySQLQueries.search_movies(
            search, stored_average=self._improvements.stored_average
        )
        return self._mapped(statement.sql, statement.params, MySQLRowMapper.summary)

    @override
    def top_movies_by_genre(
        self, genre: str, *, min_ratings: int, limit: int
    ) -> list[MovieSummaryDto]:
        statement = MySQLQueries.top_movies_by_genre(
            genre,
            min_ratings=min_ratings,
            limit=limit,
            stored_average=self._improvements.stored_average,
        )
        return self._mapped(statement.sql, statement.params, MySQLRowMapper.summary)

    @override
    def ratings_per_year(self) -> list[YearActivityDto]:
        return self._mapped(MySQLQueries.RATINGS_PER_YEAR, None, MySQLRowMapper.year_activity)

    @override
    def user_stats(self, user_id: UserId, *, top_genres: int) -> UserStatsDto:
        with self._engine.connect() as connection:
            totals = connection.execute(MySQLQueries.USER_TOTALS, {"user_id": user_id}).first()
            if totals is None:
                raise NotFoundError.user(user_id)
            genres = connection.execute(
                MySQLQueries.FAVORITE_GENRES, {"user_id": user_id, "top": top_genres}
            ).all()
        return MySQLRowMapper.user_stats(user_id, totals, list(genres))

    @override
    def movie_page(self, movie_id: MovieId) -> MoviePageDto:
        if self._improvements.single_query_movie_page:
            return self._movie_page_in_one_query(movie_id)
        params = {"movie_id": movie_id}
        with self._engine.connect() as connection:
            movie = connection.execute(MySQLQueries.MOVIE, params).first()
            if movie is None:
                raise NotFoundError.movie(movie_id)
            genres = connection.execute(MySQLQueries.MOVIE_GENRES, params).all()
            main_cast = connection.execute(MySQLQueries.MAIN_CAST, params).all()
            directors = connection.execute(MySQLQueries.DIRECTORS, params).all()
        return MySQLRowMapper.movie_page(
            movie_id, movie, list(genres), list(main_cast), list(directors)
        )

    @override
    def user_history(self, user_id: UserId, *, limit: int) -> list[RatedMovieDto]:
        params = {"user_id": user_id, "limit": limit}
        return self._mapped(MySQLQueries.USER_HISTORY, params, MySQLRowMapper.rated_movie)

    @override
    def filmography(self, person_id: PersonId) -> list[FilmographyEntryDto]:
        params = {"person": person_id}
        return self._mapped(MySQLQueries.FILMOGRAPHY, params, MySQLRowMapper.filmography_entry)

    @override
    def nearby_genres(self, query: NearbyGenresQuery) -> list[NearbyGenreDto]:
        statement = MySQLQueries.nearby_genres(query)
        return self._mapped(statement.sql, statement.params, MySQLRowMapper.nearby_genre)

    @override
    def nearby_pairs(self, query: NearbyPairsQuery) -> list[NearbyPairDto]:
        statement = MySQLQueries.nearby_pairs(query)
        return self._mapped(statement.sql, statement.params, MySQLRowMapper.nearby_pair)

    def _movie_page_in_one_query(self, movie_id: MovieId) -> MoviePageDto:
        with self._engine.connect() as connection:
            row = connection.execute(MySQLQueries.MOVIE_PAGE, {"movie_id": movie_id}).first()
        if row is None:
            raise NotFoundError.movie(movie_id)
        return MySQLRowMapper.movie_page_from_json(movie_id, row)

    def _mapped[T](
        self, sql: TextClause, params: dict[str, Any] | None, mapper: Callable[[Row], T]
    ) -> list[T]:
        with self._engine.connect() as connection:
            rows = connection.execute(sql, params)
            return [mapper(row) for row in rows]
