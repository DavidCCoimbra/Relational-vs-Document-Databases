from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, cast, override

from pymongo import UpdateOne
from pymongo.errors import BulkWriteError, DuplicateKeyError, WriteError
from pymongo.read_concern import ReadConcern

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection
from reldoc.credits.mongo.CreditsCollection import CreditsCollection
from reldoc.credits.mongo.PeopleCollection import PeopleCollection
from reldoc.ratings.mongo.RatingsCollection import RatingsCollection
from reldoc.ratings.mongo.UsersCollection import UsersCollection
from reldoc.workload.contracts.IMovieWriter import IMovieWriter
from reldoc.workload.errors.DuplicateRatingError import DuplicateRatingError
from reldoc.workload.errors.DuplicateRecordError import DuplicateRecordError
from reldoc.workload.errors.InvalidValueError import InvalidValueError
from reldoc.workload.errors.NotFoundError import NotFoundError
from reldoc.workload.mongo.MongoDocumentFactory import MongoDocumentFactory
from reldoc.workload.mongo.MongoPipelines import MongoPipelines

if TYPE_CHECKING:
    from collections.abc import Callable

    from pymongo import MongoClient
    from pymongo.client_session import ClientSession
    from pymongo.database import Database

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument
    from reldoc.workload.concurrency.ConflictCounter import ConflictCounter
    from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto
    from reldoc.workload.model.commands.AddMovieCommand import AddMovieCommand
    from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
    from reldoc.workload.model.GeoPoint import GeoPoint
    from reldoc.workload.model.Ids import MovieId, PersonId, UserId
    from reldoc.workload.model.Rating import Rating
    from reldoc.workload.mongo.documents.RatingDocument import RatingDocument
    from reldoc.workload.mongo.MongoPipelines import Filter


class MongoMovieWriter(IMovieWriter):
    DUPLICATE_KEY: ClassVar[int] = 11000
    VALIDATION_FAILED: ClassVar[int] = 121
    READ_CONCERN: ClassVar[ReadConcern] = ReadConcern("snapshot")

    def __init__(
        self,
        client: MongoClient[MongoDocument],
        database: Database[MongoDocument],
        conflicts: ConflictCounter,
        improvements: StoreImprovementsDto,
    ) -> None:
        self._client = client
        self._movies = database[MoviesCollection.NAME]
        self._users = database[UsersCollection.NAME]
        self._ratings = database[RatingsCollection.NAME]
        self._credits = database[CreditsCollection.NAME]
        self._people = database[PeopleCollection.NAME]
        self._conflicts = conflicts
        self._stored_average = improvements.stored_average

    @override
    def add_user(self, user_id: UserId, location: GeoPoint) -> None:
        try:
            self._users.insert_one(MongoDocumentFactory.user(user_id, location))
        except DuplicateKeyError as exc:
            msg = f"user {user_id}"
            raise DuplicateRecordError(msg) from exc
        except WriteError as exc:
            self._raise_if_invalid(exc)
            raise

    @override
    def rate_movie(self, command: RateMovieCommand) -> None:
        def operation(session: ClientSession) -> None:
            location = self._location_of(session, command.user_id)
            rating = MongoDocumentFactory.rating(command, location)
            self._ratings.insert_one(rating, session=session)
            self._adjust_totals(
                session, command.user_id, command.movie_id, count=1, delta=command.score.value
            )

        try:
            self._transaction(operation)
        except DuplicateKeyError as exc:
            raise DuplicateRatingError(str(command.user_id)) from exc

    @override
    def update_rating(self, user_id: UserId, movie_id: MovieId, rating: Rating) -> None:
        def operation(session: ClientSession) -> None:
            current = self._replace_rating(session, user_id, movie_id, rating)
            self._adjust_totals(session, user_id, movie_id, count=0, delta=rating.value - current)

        self._transaction(operation)

    @override
    def delete_rating(self, user_id: UserId, movie_id: MovieId) -> None:
        def operation(session: ClientSession) -> None:
            current = self._remove_rating(session, user_id, movie_id)
            self._adjust_totals(session, user_id, movie_id, count=-1, delta=-current)

        self._transaction(operation)

    @override
    def delete_user(self, user_id: UserId) -> None:
        """MongoDB has no cascade, so the steps are explicit; totals change in `movie_id` order."""

        def operation(session: ClientSession) -> None:
            own_ratings = MongoPipelines.user_ratings(user_id)
            self._subtract_from_movies(session, own_ratings)
            self._ratings.delete_many(own_ratings, session=session)
            deleted = self._users.delete_one({"_id": user_id}, session=session)
            if not deleted.deleted_count:
                raise NotFoundError.user(user_id)

        self._transaction(operation)

    @override
    def add_movie(self, command: AddMovieCommand) -> None:
        def operation(session: ClientSession) -> None:
            people = self._cast_names(session, command)
            document = MongoDocumentFactory.movie(
                command, people, stored_average=self._stored_average
            )
            self._movies.insert_one(document, session=session)
            if command.cast:
                self._credits.insert_many(
                    MongoDocumentFactory.cast_credits(command), session=session
                )

        msg = f"movie {command.movie_id} or one of its credits"
        try:
            self._transaction(operation)
        except DuplicateKeyError as exc:
            raise DuplicateRecordError(msg) from exc
        except BulkWriteError as exc:
            if any(error["code"] == self.DUPLICATE_KEY for error in exc.details["writeErrors"]):
                raise DuplicateRecordError(msg) from exc
            raise

    def _subtract_from_movies(self, session: ClientSession, own_ratings: Filter) -> None:
        ratings = self._ratings.find(own_ratings, session=session).sort("_id", 1)
        updates = [
            UpdateOne(
                {"_id": row["_id"]["movie_id"]},
                MongoPipelines.movie_totals_change(
                    -1, -row["rating"], stored_average=self._stored_average
                ),
            )
            for row in ratings
        ]
        if updates:
            self._movies.bulk_write(updates, session=session)

    def _cast_names(self, session: ClientSession, command: AddMovieCommand) -> dict[PersonId, str]:
        ids = [credit.person_id for credit in command.cast]
        people = {
            row["_id"]: row["name"]
            for row in self._people.find({"_id": {"$in": ids}}, session=session)
        }
        if set(ids) - people.keys():
            raise NotFoundError.cast_of(command.movie_id)
        return people

    def _transaction(self, operation: Callable[[ClientSession], None]) -> None:
        """`with_transaction` retries on a write conflict; every attempt after the first counts."""
        attempts = 0

        def counted(session: ClientSession) -> None:
            nonlocal attempts
            attempts += 1
            if attempts > 1:
                self._conflicts.add()
            operation(session)

        with self._client.start_session() as session:
            try:
                session.with_transaction(
                    counted,
                    read_concern=self.READ_CONCERN,
                    write_concern=self._client.write_concern,
                )
            except WriteError as exc:
                self._raise_if_invalid(exc)
                raise

    @classmethod
    def _raise_if_invalid(cls, exc: WriteError) -> None:
        if exc.code == cls.VALIDATION_FAILED:
            raise InvalidValueError(str(exc.details or exc)) from exc

    def _adjust_totals(
        self,
        session: ClientSession,
        user_id: UserId,
        movie_id: MovieId,
        *,
        count: int,
        delta: float,
    ) -> None:
        movie_change = MongoPipelines.movie_totals_change(
            count, delta, stored_average=self._stored_average
        )
        movie = self._movies.update_one({"_id": movie_id}, movie_change, session=session)
        if not movie.matched_count:
            raise NotFoundError.movie(movie_id)
        user_change = {"$inc": {"rating_count": count, "rating_sum": delta}}
        user = self._users.update_one({"_id": user_id}, user_change, session=session)
        if not user.matched_count:
            raise NotFoundError.user(user_id)

    def _location_of(self, session: ClientSession, user_id: UserId) -> MongoDocument:
        user = self._users.find_one({"_id": user_id}, {"location": 1}, session=session)
        if user is None:
            raise NotFoundError.user(user_id)
        location: MongoDocument = user["location"]
        return location

    def _replace_rating(
        self, session: ClientSession, user_id: UserId, movie_id: MovieId, rating: Rating
    ) -> float:
        previous = self._ratings.find_one_and_update(
            self._rating_key(user_id, movie_id), {"$set": {"rating": rating.value}}, session=session
        )
        return self._rating_of(previous, user_id, movie_id)

    def _remove_rating(self, session: ClientSession, user_id: UserId, movie_id: MovieId) -> float:
        previous = self._ratings.find_one_and_delete(
            self._rating_key(user_id, movie_id), session=session
        )
        return self._rating_of(previous, user_id, movie_id)

    @staticmethod
    def _rating_key(user_id: UserId, movie_id: MovieId) -> dict[str, Any]:
        return {"_id": {"user_id": user_id, "movie_id": movie_id}}

    @staticmethod
    def _rating_of(previous: MongoDocument | None, user_id: UserId, movie_id: MovieId) -> float:
        if previous is None:
            raise NotFoundError.rating(user_id, movie_id)
        return float(cast("RatingDocument", previous)["rating"])
