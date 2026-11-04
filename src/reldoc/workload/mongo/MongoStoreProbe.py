from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection
from reldoc.credits.mongo.CreditsCollection import CreditsCollection
from reldoc.framework.core.errors.NotFoundError import NotFoundError
from reldoc.ratings.mongo.RatingsCollection import RatingsCollection
from reldoc.ratings.mongo.UsersCollection import UsersCollection
from reldoc.workload.concurrency.Contention import Contention
from reldoc.workload.contracts.IStoreProbe import IStoreProbe

if TYPE_CHECKING:
    from pymongo.client_session import ClientSession
    from pymongo.database import Database

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument
    from reldoc.workload.concurrency.ConflictCounter import ConflictCounter
    from reldoc.workload.model.Ids import MovieId


class MongoStoreProbe(IStoreProbe):
    def __init__(self, database: Database[MongoDocument], conflicts: ConflictCounter) -> None:
        self._database = database
        self._conflicts = conflicts

    @override
    def total_mismatches(self) -> int:
        return self._mismatches(MoviesCollection.NAME, "movie_id") + self._mismatches(
            UsersCollection.NAME, "user_id"
        )

    @override
    def contention(self) -> Contention:
        status = self._database.client.admin.command("serverStatus")
        return Contention(
            self._conflicts.value(),
            aborted_transactions=int(status["transactions"]["totalAborted"]),
        )

    @override
    def movie_rating_count(self, movie_id: MovieId) -> int:
        row = self._database[MoviesCollection.NAME].find_one({"_id": movie_id}, {"rating_count": 1})
        if row is None:
            msg = f"movie {movie_id}"
            raise NotFoundError(msg)
        return int(row["rating_count"])

    @override
    def set_rating_count_unsafely(self, movie_id: MovieId, value: int) -> None:
        self._database[MoviesCollection.NAME].update_one(
            {"_id": movie_id}, {"$set": {"rating_count": value}}
        )

    @override
    def increment_rating_count(self, movie_id: MovieId) -> None:
        self._database[MoviesCollection.NAME].update_one(
            {"_id": movie_id}, {"$inc": {"rating_count": 1}}
        )

    @override
    def delete_movie(self, movie_id: MovieId) -> None:
        """One transaction, as in MySQL, so the cost measured for the indexes compares."""
        with self._database.client.start_session() as session:

            def operation(session: ClientSession) -> None:
                self._database[CreditsCollection.NAME].delete_many(
                    {"movie_id": movie_id}, session=session
                )
                self._database[MoviesCollection.NAME].delete_one({"_id": movie_id}, session=session)

            session.with_transaction(operation)

    @override
    def connect(self) -> None:
        self._database.client.admin.command("ping")

    def _mismatches(self, collection: str, key: str) -> int:
        """Compared in the server: group the ratings, then look up the stored totals by `_id`."""
        pipeline: list[dict[str, Any]] = [
            {"$group": {"_id": f"$_id.{key}", "c": {"$sum": 1}, "s": {"$sum": "$rating"}}},
            {
                "$lookup": {
                    "from": collection,
                    "localField": "_id",
                    "foreignField": "_id",
                    "as": "stored",
                    "pipeline": [{"$project": {"rating_count": 1, "rating_sum": 1}}],
                }
            },
            {"$unwind": "$stored"},
            {
                "$group": {
                    "_id": None,
                    "with_totals": {"$sum": {"$cond": [self._has_totals("$stored"), 1, 0]}},
                    "wrong": {
                        "$sum": {
                            "$cond": [
                                {
                                    "$or": [
                                        {"$ne": ["$c", "$stored.rating_count"]},
                                        {"$ne": ["$s", "$stored.rating_sum"]},
                                    ]
                                },
                                1,
                                0,
                            ]
                        }
                    },
                }
            },
        ]
        rows = list(self._database[RatingsCollection.NAME].aggregate(pipeline))
        rated_with_totals = rows[0]["with_totals"] if rows else 0
        wrong = rows[0]["wrong"] if rows else 0
        with_totals = self._database[collection].count_documents(
            {"$or": [{"rating_count": {"$ne": 0}}, {"rating_sum": {"$ne": 0}}]}
        )
        return int(wrong) + with_totals - int(rated_with_totals)

    @staticmethod
    def _has_totals(document: str) -> dict[str, Any]:
        return {
            "$or": [
                {"$ne": [f"{document}.rating_count", 0]},
                {"$ne": [f"{document}.rating_sum", 0]},
            ]
        }
