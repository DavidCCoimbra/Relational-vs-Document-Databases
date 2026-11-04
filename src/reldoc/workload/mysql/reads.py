"""R1 to R8 in MySQL: run the query, map the rows (ADRs 0013, 0014 and 0019)."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from bda.core.errors import NotFoundError
from bda.workload.mysql import mappers, queries
from bda.workload.store import MovieStore

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine

    from bda.workload.improvements import StoreImprovements
    from bda.workload.model import (
        FilmographyEntry,
        MovieId,
        MoviePage,
        MovieSearch,
        MovieSummary,
        PersonId,
        RatedMovie,
        UserId,
        UserStats,
        YearActivity,
    )


class MySQLReads(MovieStore):
    _read_engine: Engine
    _improvements: StoreImprovements

    @override
    def search_movies(self, search: MovieSearch) -> list[MovieSummary]:
        statement = queries.search_movies(search, stored_average=self._improvements.stored_average)
        with self._read_engine.connect() as connection:
            rows = connection.execute(statement.sql, statement.params)
            return [mappers.to_summary(row) for row in rows]

    @override
    def top_movies_by_genre(
        self, genre: str, *, min_ratings: int, limit: int
    ) -> list[MovieSummary]:
        statement = queries.top_movies_by_genre(
            genre,
            min_ratings=min_ratings,
            limit=limit,
            stored_average=self._improvements.stored_average,
        )
        with self._read_engine.connect() as connection:
            rows = connection.execute(statement.sql, statement.params)
            return [mappers.to_summary(row) for row in rows]

    @override
    def ratings_per_year(self) -> list[YearActivity]:
        with self._read_engine.connect() as connection:
            rows = connection.execute(queries.RATINGS_PER_YEAR)
            return [mappers.to_year_activity(row) for row in rows]

    @override
    def user_stats(self, user_id: UserId, *, top_genres: int) -> UserStats:
        with self._read_engine.connect() as connection:
            totals = connection.execute(queries.USER_TOTALS, {"user_id": user_id}).first()
            if totals is None:
                msg = f"user {user_id}"
                raise NotFoundError(msg)
            genres = connection.execute(
                queries.FAVORITE_GENRES, {"user_id": user_id, "top": top_genres}
            ).all()
        return mappers.to_user_stats(user_id, totals, list(genres))

    @override
    def movie_page(self, movie_id: MovieId) -> MoviePage:
        if self._improvements.single_query_movie_page:
            return self._movie_page_in_one_query(movie_id)
        params = {"movie_id": movie_id}
        with self._read_engine.connect() as connection:
            movie = connection.execute(queries.MOVIE, params).first()
            if movie is None:
                msg = f"movie {movie_id}"
                raise NotFoundError(msg)
            genres = connection.execute(queries.MOVIE_GENRES, params).all()
            main_cast = connection.execute(queries.MAIN_CAST, params).all()
            directors = connection.execute(queries.DIRECTORS, params).all()
        return mappers.to_movie_page(
            movie_id, movie, list(genres), list(main_cast), list(directors)
        )

    def _movie_page_in_one_query(self, movie_id: MovieId) -> MoviePage:
        with self._read_engine.connect() as connection:
            row = connection.execute(queries.MOVIE_PAGE, {"movie_id": movie_id}).first()
        if row is None:
            msg = f"movie {movie_id}"
            raise NotFoundError(msg)
        return mappers.to_movie_page_from_json(movie_id, row)

    @override
    def user_history(self, user_id: UserId, *, limit: int) -> list[RatedMovie]:
        with self._read_engine.connect() as connection:
            rows = connection.execute(queries.USER_HISTORY, {"user_id": user_id, "limit": limit})
            return [mappers.to_rated_movie(row) for row in rows]

    @override
    def filmography(self, person_id: PersonId) -> list[FilmographyEntry]:
        with self._read_engine.connect() as connection:
            rows = connection.execute(queries.FILMOGRAPHY, {"person": person_id})
            return [mappers.to_filmography_entry(row) for row in rows]
