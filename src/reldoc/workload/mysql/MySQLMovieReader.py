from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.workload.contracts.IMovieReader import IMovieReader
from reldoc.workload.errors.NotFoundError import NotFoundError
from reldoc.workload.mysql.MySQLQueries import MySQLQueries
from reldoc.workload.mysql.MySQLRowMapper import MySQLRowMapper

if TYPE_CHECKING:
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


class MySQLMovieReader(IMovieReader):
    def __init__(self, read_engine: Engine, improvements: StoreImprovementsDto) -> None:
        self._engine = read_engine
        self._improvements = improvements

    @override
    def search_movies(self, search: MovieSearchQuery) -> list[MovieSummaryDto]:
        statement = MySQLQueries.search_movies(
            search, stored_average=self._improvements.stored_average
        )
        with self._engine.connect() as connection:
            rows = connection.execute(statement.sql, statement.params)
            return [MySQLRowMapper.summary(row) for row in rows]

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
        with self._engine.connect() as connection:
            rows = connection.execute(statement.sql, statement.params)
            return [MySQLRowMapper.summary(row) for row in rows]

    @override
    def ratings_per_year(self) -> list[YearActivityDto]:
        with self._engine.connect() as connection:
            rows = connection.execute(MySQLQueries.RATINGS_PER_YEAR)
            return [MySQLRowMapper.year_activity(row) for row in rows]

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
        with self._engine.connect() as connection:
            rows = connection.execute(
                MySQLQueries.USER_HISTORY, {"user_id": user_id, "limit": limit}
            )
            return [MySQLRowMapper.rated_movie(row) for row in rows]

    @override
    def filmography(self, person_id: PersonId) -> list[FilmographyEntryDto]:
        with self._engine.connect() as connection:
            rows = connection.execute(MySQLQueries.FILMOGRAPHY, {"person": person_id})
            return [MySQLRowMapper.filmography_entry(row) for row in rows]

    @override
    def nearby_genres(self, query: NearbyGenresQuery) -> list[NearbyGenreDto]:
        statement = MySQLQueries.nearby_genres(query)
        with self._engine.connect() as connection:
            rows = connection.execute(statement.sql, statement.params)
            return [MySQLRowMapper.nearby_genre(row) for row in rows]

    @override
    def nearby_pairs(self, query: NearbyPairsQuery) -> list[NearbyPairDto]:
        statement = MySQLQueries.nearby_pairs(query)
        with self._engine.connect() as connection:
            rows = connection.execute(statement.sql, statement.params)
            return [MySQLRowMapper.nearby_pair(row) for row in rows]

    def _movie_page_in_one_query(self, movie_id: MovieId) -> MoviePageDto:
        with self._engine.connect() as connection:
            row = connection.execute(MySQLQueries.MOVIE_PAGE, {"movie_id": movie_id}).first()
        if row is None:
            raise NotFoundError.movie(movie_id)
        return MySQLRowMapper.movie_page_from_json(movie_id, row)
