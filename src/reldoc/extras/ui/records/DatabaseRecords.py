from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

import pandas as pd
from sqlalchemy import text

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection
from reldoc.credits.CreditRules import CreditRules
from reldoc.ratings.mongo.RatingsCollection import RatingsCollection
from reldoc.ratings.mongo.UsersCollection import UsersCollection

if TYPE_CHECKING:
    from pymongo.database import Database
    from sqlalchemy import TextClause
    from sqlalchemy.engine import Engine

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument


class DatabaseRecords:
    MOVIE: ClassVar[dict[str, TextClause]] = {
        "movies": text("SELECT * FROM movies WHERE movie_id = :id"),
        "genres": text(
            "SELECT g.* FROM movie_genres mg JOIN genres g ON g.genre_id = mg.genre_id"
            " WHERE mg.movie_id = :id ORDER BY g.name"
        ),
        "cast_credits (first 10)": text(
            "SELECT c.cast_order, c.person_id, p.name, c.character_name FROM cast_credits c"
            " JOIN people p ON p.person_id = c.person_id WHERE c.movie_id = :id"
            " ORDER BY c.cast_order, c.person_id LIMIT 10"
        ),
        "directors": text(
            "SELECT c.person_id, p.name FROM crew_credits c JOIN people p ON p.person_id ="  # noqa: S608 - a fixed constant, no input
            f" c.person_id WHERE c.movie_id = :id AND c.job = '{CreditRules.DIRECTOR_JOB}'"
        ),
    }
    USER: ClassVar[dict[str, TextClause]] = {
        "users": text(
            "SELECT user_id, rating_count, rating_sum,"
            " ST_AsText(location, 'axis-order=long-lat') AS location FROM users WHERE user_id = :id"
        ),
        "ratings (latest 5)": text(
            "SELECT user_id, movie_id, rating, rated_at FROM ratings WHERE user_id = :id"
            " ORDER BY rated_at DESC LIMIT 5"
        ),
    }

    def __init__(self, engine: Engine, database: Database[MongoDocument]) -> None:
        self._engine = engine
        self._database = database

    def mysql_movie(self, movie_id: int) -> dict[str, pd.DataFrame]:
        return self._tables(self.MOVIE, movie_id)

    def mysql_user(self, user_id: int) -> dict[str, pd.DataFrame]:
        return self._tables(self.USER, user_id)

    def mongo_movie(self, movie_id: int) -> MongoDocument | None:
        return self._database[MoviesCollection.NAME].find_one({"_id": movie_id})

    def mongo_user(self, user_id: int) -> dict[str, Any]:
        ratings = (
            self._database[RatingsCollection.NAME]
            .find({"_id.user_id": user_id})
            .sort("rated_at", -1)
            .limit(5)
        )
        return {
            "users": self._database[UsersCollection.NAME].find_one({"_id": user_id}),
            "ratings (latest 5)": list(ratings),
        }

    def _tables(self, queries: dict[str, TextClause], key: int) -> dict[str, pd.DataFrame]:
        with self._engine.connect() as connection:
            return {
                name: pd.DataFrame(connection.execute(query, {"id": key}).mappings().all())
                for name, query in queries.items()
            }
