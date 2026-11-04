"""Writes in MongoDB: queries and pipelines (ADRs 0014, 0016 and 0019)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast, override

from pymongo import UpdateOne
from pymongo.errors import DuplicateKeyError

from bda.core.errors import DuplicateRatingError, DuplicateRecordError, NotFoundError
from bda.workload.mongo.documents import (
    RatingDocument,
    new_cast_credit_documents,
    new_movie_document,
    new_rating_document,
    user_ratings_filter,
)
from bda.workload.store import MovieStore

if TYPE_CHECKING:
    from collections.abc import Callable

    from pymongo import MongoClient
    from pymongo.client_session import ClientSession
    from pymongo.database import Database

    from bda.infrastructure.mongo import MongoDocument
    from bda.workload.conflicts import ConflictCounter
    from bda.workload.improvements import StoreImprovements
    from bda.workload.model import MovieId, NewMovie, NewRating, Rating, UserId


class MongoWrites(MovieStore):
    """W1 to W4 in MongoDB: each operation is one transaction."""

    _client: MongoClient[MongoDocument]
    _database: Database[MongoDocument]
    _conflicts: ConflictCounter
    _improvements: StoreImprovements

    def _transaction(self, operation: Callable[[ClientSession], None]) -> None:
        """Commit, retrying on a write conflict. `with_transaction` handles the retries."""
        attempts = 0

        def counted(session: ClientSession) -> None:
            nonlocal attempts
            attempts += 1
            if attempts > 1:
                self._conflicts.add()
            operation(session)

        with self._client.start_session() as session:
            session.with_transaction(counted)

    def _movie_totals_change(self, count: int, delta: float) -> Any:  # noqa: ANN401 - update or pipeline
        """With a stored average, the update needs a pipeline, as it depends on the new totals."""
        if not self._improvements.stored_average:
            return {"$inc": {"rating_count": count, "rating_sum": delta}}
        return [
            {
                "$set": {
                    "rating_count": {"$add": ["$rating_count", count]},
                    "rating_sum": {"$add": ["$rating_sum", delta]},
                }
            },
            {
                "$set": {
                    "average_rating": {
                        "$cond": [
                            {"$gt": ["$rating_count", 0]},
                            {"$divide": ["$rating_sum", "$rating_count"]},
                            None,
                        ]
                    }
                }
            },
        ]

    def _adjust_totals(
        self,
        session: ClientSession,
        user_id: UserId,
        movie_id: MovieId,
        *,
        count: int,
        delta: float,
    ) -> None:
        change = {"$inc": {"rating_count": count, "rating_sum": delta}}
        movie_change = self._movie_totals_change(count, delta)
        movie = self._database["movies"].update_one(
            {"_id": movie_id}, movie_change, session=session
        )
        if not movie.matched_count:
            msg = f"movie {movie_id}"
            raise NotFoundError(msg)
        user = self._database["users"].update_one({"_id": user_id}, change, session=session)
        if not user.matched_count:
            msg = f"user {user_id}"
            raise NotFoundError(msg)

    @override
    def add_user(self, user_id: UserId) -> None:
        try:
            self._database["users"].insert_one(
                {"_id": user_id, "rating_count": 0, "rating_sum": 0.0}
            )
        except DuplicateKeyError as exc:
            msg = f"user {user_id}"
            raise DuplicateRecordError(msg) from exc

    @override
    def rate_movie(self, rating: NewRating) -> None:
        def operation(session: ClientSession) -> None:
            self._database["ratings"].insert_one(new_rating_document(rating), session=session)
            self._adjust_totals(
                session, rating.user_id, rating.movie_id, count=1, delta=rating.score.value
            )

        try:
            self._transaction(operation)
        except DuplicateKeyError as exc:
            raise DuplicateRatingError(str(rating.user_id)) from exc

    @override
    def update_rating(self, user_id: UserId, movie_id: MovieId, rating: Rating) -> None:
        def operation(session: ClientSession) -> None:
            change = {"$set": {"rating": rating.value}}
            current = self._current_rating(session, user_id, movie_id, change)
            self._adjust_totals(session, user_id, movie_id, count=0, delta=rating.value - current)

        self._transaction(operation)

    def _current_rating(
        self, session: ClientSession, user_id: UserId, movie_id: MovieId, change: dict[str, Any]
    ) -> float:
        key = {"user_id": user_id, "movie_id": movie_id}
        ratings = self._database["ratings"]
        if change:
            previous = ratings.find_one_and_update({"_id": key}, change, session=session)
        else:
            previous = ratings.find_one_and_delete({"_id": key}, session=session)
        if previous is None:
            msg = f"rating of user {user_id} for movie {movie_id}"
            raise NotFoundError(msg)
        return float(cast("RatingDocument", previous)["rating"])

    @override
    def delete_rating(self, user_id: UserId, movie_id: MovieId) -> None:
        def operation(session: ClientSession) -> None:
            current = self._current_rating(session, user_id, movie_id, {})
            self._adjust_totals(session, user_id, movie_id, count=-1, delta=-current)

        self._transaction(operation)

    @override
    def delete_user(self, user_id: UserId) -> None:
        """Explicit steps, because MongoDB has no cascade (ADR 0013). Totals in `movie_id` order."""

        def operation(session: ClientSession) -> None:
            ratings = (
                self._database["ratings"]
                .find(user_ratings_filter(user_id), session=session)
                .sort("_id", 1)
            )
            updates = [
                UpdateOne(
                    {"_id": row["_id"]["movie_id"]},
                    self._movie_totals_change(-1, -row["rating"]),
                )
                for row in ratings
            ]
            if updates:
                self._database["movies"].bulk_write(updates, session=session)
            self._database["ratings"].delete_many(user_ratings_filter(user_id), session=session)
            deleted = self._database["users"].delete_one({"_id": user_id}, session=session)
            if not deleted.deleted_count:
                msg = f"user {user_id}"
                raise NotFoundError(msg)

        self._transaction(operation)

    @override
    def add_movie(self, movie: NewMovie) -> None:
        def operation(session: ClientSession) -> None:
            ids = [credit.person_id for credit in movie.cast]
            people = {
                row["_id"]: row["name"]
                for row in self._database["people"].find({"_id": {"$in": ids}}, session=session)
            }
            if set(ids) - people.keys():
                msg = f"a person in the cast of movie {movie.movie_id}"
                raise NotFoundError(msg)
            document = new_movie_document(
                movie, people, stored_average=self._improvements.stored_average
            )
            self._database["movies"].insert_one(document, session=session)
            if movie.cast:
                credits_collection = self._database["credits"]
                credits_collection.insert_many(new_cast_credit_documents(movie), session=session)

        try:
            self._transaction(operation)
        except DuplicateKeyError as exc:
            msg = f"movie {movie.movie_id} or one of its credits"
            raise DuplicateRecordError(msg) from exc
