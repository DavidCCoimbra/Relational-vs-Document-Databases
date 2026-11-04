"""Inspection of MongoDB, for tests and measurements."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from bda.core.errors import NotFoundError
from bda.workload.probe import Contention, StoreProbe

if TYPE_CHECKING:
    from pymongo.client_session import ClientSession
    from pymongo.database import Database

    from bda.infrastructure.mongo import MongoDocument
    from bda.workload.conflicts import ConflictCounter
    from bda.workload.model import MovieId


class MongoProbe(StoreProbe):
    _database: Database[MongoDocument]
    _conflicts: ConflictCounter

    def _mismatches(self, collection: str, key: str) -> int:
        """Compares in the server: group the ratings, then look up the stored totals by `_id`."""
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
            {"$unwind": {"path": "$stored", "preserveNullAndEmptyArrays": True}},
            {
                "$group": {
                    "_id": None,
                    "matched": {"$sum": {"$cond": [{"$gt": ["$stored._id", None]}, 1, 0]}},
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
        rows = list(self._database["ratings"].aggregate(pipeline))
        matched = rows[0]["matched"] if rows else 0
        wrong = rows[0]["wrong"] if rows else 0
        with_totals = self._database[collection].count_documents(
            {"$or": [{"rating_count": {"$ne": 0}}, {"rating_sum": {"$ne": 0}}]}
        )
        return int(wrong) + max(0, with_totals - int(matched))

    @override
    def total_mismatches(self) -> int:
        return self._mismatches("movies", "movie_id") + self._mismatches("users", "user_id")

    @override
    def contention(self) -> Contention:
        status = self._database.client.admin.command("serverStatus")
        return Contention(
            self._conflicts.value(),
            aborted_transactions=int(status["transactions"]["totalAborted"]),
        )

    @override
    def movie_rating_count(self, movie_id: MovieId) -> int:
        row = self._database["movies"].find_one({"_id": movie_id}, {"rating_count": 1})
        if row is None:
            msg = f"movie {movie_id}"
            raise NotFoundError(msg)
        return int(row["rating_count"])

    @override
    def set_rating_count_unsafely(self, movie_id: MovieId, value: int) -> None:
        self._database["movies"].update_one({"_id": movie_id}, {"$set": {"rating_count": value}})

    @override
    def increment_rating_count(self, movie_id: MovieId) -> None:
        self._database["movies"].update_one({"_id": movie_id}, {"$inc": {"rating_count": 1}})

    @override
    def delete_movie(self, movie_id: MovieId) -> None:
        """One transaction, as in MySQL, so the cost measured for the indexes is comparable."""
        with self._database.client.start_session() as session:

            def operation(session: ClientSession) -> None:
                self._database["credits"].delete_many({"movie_id": movie_id}, session=session)
                self._database["movies"].delete_one({"_id": movie_id}, session=session)

            session.with_transaction(operation)

    @override
    def connect(self) -> None:
        self._database.client.admin.command("ping")
