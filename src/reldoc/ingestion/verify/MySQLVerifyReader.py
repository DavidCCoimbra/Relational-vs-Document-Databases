from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from sqlalchemy import bindparam, text

from reldoc.credits.CreditRules import CreditRules
from reldoc.credits.enums.CreditType import CreditType
from reldoc.ingestion.verify.contracts.IVerifyReader import IVerifyReader
from reldoc.ratings.mysql.GeographicPoint import GeographicPoint

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.engine import Connection, Engine
    from sqlalchemy.sql.elements import TextClause

    from reldoc.ingestion.verify.contracts.IVerifyReader import (
        CreditFields,
        Locations,
        MovieFields,
        RatingValues,
        Totals,
    )


class MySQLVerifyReader(IVerifyReader):
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @override
    def counts(self) -> dict[str, int]:
        with self._engine.connect() as connection:
            return {
                "movies": self._count(connection, "movies"),
                "users": self._count(connection, "users"),
                "ratings": self._count(connection, "ratings"),
                "people": self._count(connection, "people"),
                "credits": self._scalar(
                    connection,
                    "SELECT (SELECT COUNT(*) FROM cast_credits)"
                    " + (SELECT COUNT(*) FROM crew_credits)",
                ),
            }

    @override
    def totals(self) -> dict[str, Totals]:
        with self._engine.connect() as connection:
            return {
                self.BY_MOVIE: self._totals(
                    connection, "SELECT movie_id, COUNT(*), SUM(rating) FROM ratings GROUP BY 1"
                ),
                self.BY_USER: self._totals(
                    connection, "SELECT user_id, COUNT(*), SUM(rating) FROM ratings GROUP BY 1"
                ),
                self.STORED_MOVIES: self._totals(
                    connection, "SELECT movie_id, rating_count, rating_sum FROM movies"
                ),
                self.STORED_USERS: self._totals(
                    connection, "SELECT user_id, rating_count, rating_sum FROM users"
                ),
            }

    @override
    def locations(self) -> Locations:
        query = text("SELECT user_id, ST_AsText(location, 'axis-order=long-lat') FROM users")
        with self._engine.connect() as connection:
            rows = connection.execute(query).all()
        return {row[0]: GeographicPoint.parse(row[1]) for row in rows}

    @override
    def ratings(self, sample: Sequence[int]) -> RatingValues:
        query = self._for_movies(
            "SELECT user_id, movie_id, rating, rated_at FROM ratings WHERE movie_id IN :movies"
        )
        with self._engine.connect() as connection:
            rows = connection.execute(query, {"movies": list(sample)}).all()
        return {
            (row[0], row[1]): (float(row[2]), row[3].isoformat(timespec="seconds")) for row in rows
        }

    @override
    def credits(self, sample: Sequence[int]) -> CreditFields:
        cast = self._for_movies(
            "SELECT credit_id, movie_id, person_id, character_name, cast_order"
            " FROM cast_credits WHERE movie_id IN :movies"
        )
        crew = self._for_movies(
            "SELECT credit_id, movie_id, person_id, department, job"
            " FROM crew_credits WHERE movie_id IN :movies"
        )
        movies = {"movies": list(sample)}
        with self._engine.connect() as connection:
            found: CreditFields = {
                row[0]: (row[1], row[2], CreditType.CAST.value, row[3], row[4], None, None)
                for row in connection.execute(cast, movies)
            }
            found |= {
                row[0]: (row[1], row[2], CreditType.CREW.value, None, None, row[3], row[4])
                for row in connection.execute(crew, movies)
            }
        return found

    @override
    def movies(self, sample: Sequence[int]) -> dict[int, MovieFields]:
        with self._engine.connect() as connection:
            return {movie: self._movie(connection, movie) for movie in sample}

    def _movie(self, connection: Connection, movie: int) -> MovieFields:
        row = (
            connection.execute(
                text(
                    "SELECT movie_id, title, original_title, original_language, release_date,"
                    " status, runtime, budget, revenue, adult, tmdb_vote_count, rating_count,"
                    " rating_sum, collection_id FROM movies WHERE movie_id = :movie"
                ),
                {"movie": movie},
            )
            .mappings()
            .one()
        )
        return {
            **dict(row),
            "adult": None if row["adult"] is None else bool(row["adult"]),
            "rating_sum": float(row["rating_sum"]),
            "release_date": str(row["release_date"]) if row["release_date"] else None,
            "genres": self._ids(connection, "SELECT genre_id FROM movie_genres", movie),
            "companies": self._ids(connection, "SELECT company_id FROM movie_companies", movie),
            "keywords": self._ids(connection, "SELECT keyword_id FROM movie_keywords", movie),
            "cast_people": self._ids(connection, "SELECT person_id FROM cast_credits", movie),
            "directors": self._ids(
                connection,
                "SELECT person_id FROM crew_credits",
                movie,
                job=CreditRules.DIRECTOR_JOB,
            ),
        }

    @staticmethod
    def _ids(connection: Connection, select: str, movie: int, job: str | None = None) -> list[int]:
        where = " WHERE movie_id = :movie" + (" AND job = :job" if job else "")
        rows = connection.execute(text(select + where), {"movie": movie, "job": job})
        return sorted({row[0] for row in rows})

    @staticmethod
    def _for_movies(sql: str) -> TextClause:
        return text(sql).bindparams(bindparam("movies", expanding=True))

    @classmethod
    def _count(cls, connection: Connection, table: str) -> int:
        return cls._scalar(connection, f"SELECT COUNT(*) FROM {table}")  # noqa: S608 - fixed table names

    @staticmethod
    def _scalar(connection: Connection, sql: str) -> int:
        return int(connection.execute(text(sql)).scalar_one())

    @staticmethod
    def _totals(connection: Connection, sql: str) -> Totals:
        rows: list[Any] = list(connection.execute(text(sql)))
        return {int(row[0]): (int(row[1]), float(row[2])) for row in rows}
