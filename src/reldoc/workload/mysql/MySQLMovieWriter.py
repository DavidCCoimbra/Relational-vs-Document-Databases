from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from sqlalchemy.exc import DBAPIError, IntegrityError

from reldoc.workload.contracts.IMovieWriter import IMovieWriter
from reldoc.workload.errors.DuplicateRatingError import DuplicateRatingError
from reldoc.workload.errors.DuplicateRecordError import DuplicateRecordError
from reldoc.workload.errors.InvalidValueError import InvalidValueError
from reldoc.workload.errors.NotFoundError import NotFoundError
from reldoc.workload.mysql.enums.MySQLErrorCode import MySQLErrorCode
from reldoc.workload.mysql.MySQLQueries import MySQLQueries
from reldoc.workload.mysql.RetryPolicy import RetryPolicy

if TYPE_CHECKING:
    from collections.abc import Callable

    from sqlalchemy.engine import Connection, Engine

    from reldoc.workload.concurrency.ConflictCounter import ConflictCounter
    from reldoc.workload.model.commands.AddMovieCommand import AddMovieCommand
    from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
    from reldoc.workload.model.GeoPoint import GeoPoint
    from reldoc.workload.model.Ids import MovieId, UserId
    from reldoc.workload.model.Rating import Rating


class MySQLMovieWriter(IMovieWriter):
    RETRY_POLICY: ClassVar[RetryPolicy] = RetryPolicy()

    def __init__(self, engine: Engine, conflicts: ConflictCounter) -> None:
        self._engine = engine
        self._conflicts = conflicts

    @override
    def add_user(self, user_id: UserId, location: GeoPoint) -> None:
        try:
            with self._engine.begin() as connection:
                params = {"id": user_id, "location": MySQLQueries.location(location)}
                connection.execute(MySQLQueries.ADD_USER, params)
        except IntegrityError as exc:
            msg = f"user {user_id}"
            raise DuplicateRecordError(msg) from exc

    @override
    def rate_movie(self, command: RateMovieCommand) -> None:
        params = {
            "user_id": command.user_id,
            "movie_id": command.movie_id,
            "rating": command.score.value,
            "rated_at": command.stored_at.replace(tzinfo=None),
        }

        def operation(connection: Connection) -> None:
            # Totals first: the insert's foreign keys take shared locks on the movie and user,
            # and two clients upgrading those to exclusive for the same movie deadlock.
            self._adjust_totals(
                connection, command.user_id, command.movie_id, count=1, delta=command.score.value
            )
            connection.execute(MySQLQueries.INSERT_RATING, params)

        try:
            self._transaction(operation)
        except IntegrityError as exc:
            match self._error_code(exc):
                case MySQLErrorCode.DUPLICATE_KEY:
                    raise DuplicateRatingError(str(command.user_id)) from exc
                case MySQLErrorCode.MISSING_PARENT:
                    msg = f"user {command.user_id} or movie {command.movie_id}"
                    raise NotFoundError(msg) from exc
                case _:
                    raise InvalidValueError(str(exc.orig)) from exc

    @override
    def update_rating(self, user_id: UserId, movie_id: MovieId, rating: Rating) -> None:
        def operation(connection: Connection) -> None:
            current = self._locked_rating(connection, user_id, movie_id)
            connection.execute(
                MySQLQueries.UPDATE_RATING,
                {"rating": rating.value, "user_id": user_id, "movie_id": movie_id},
            )
            self._adjust_totals(
                connection, user_id, movie_id, count=0, delta=rating.value - current
            )

        self._transaction(operation)

    @override
    def delete_rating(self, user_id: UserId, movie_id: MovieId) -> None:
        def operation(connection: Connection) -> None:
            current = self._locked_rating(connection, user_id, movie_id)
            connection.execute(
                MySQLQueries.DELETE_RATING, {"user_id": user_id, "movie_id": movie_id}
            )
            self._adjust_totals(connection, user_id, movie_id, count=-1, delta=-current)

        self._transaction(operation)

    @override
    def delete_user(self, user_id: UserId) -> None:
        """The cascade removes the ratings but not their effect on the movie totals, so one
        statement updates the totals first, through the `(user_id, movie_id)` key."""

        def operation(connection: Connection) -> None:
            connection.execute(MySQLQueries.SUBTRACT_USER_RATINGS_FROM_MOVIES, {"user_id": user_id})
            deleted = connection.execute(MySQLQueries.DELETE_USER, {"user_id": user_id})
            if not deleted.rowcount:
                raise NotFoundError.user(user_id)

        self._transaction(operation)

    @override
    def add_movie(self, command: AddMovieCommand) -> None:
        def operation(connection: Connection) -> None:
            connection.execute(MySQLQueries.INSERT_MOVIE, self._movie_params(command))
            if command.genres:
                connection.execute(MySQLQueries.INSERT_GENRE, self._genre_params(command))
                connection.execute(
                    MySQLQueries.INSERT_MOVIE_GENRE, self._movie_genre_params(command)
                )
            if command.cast:
                connection.execute(MySQLQueries.INSERT_CAST_CREDIT, self._cast_params(command))

        try:
            self._transaction(operation)
        except IntegrityError as exc:
            match self._error_code(exc):
                case MySQLErrorCode.DUPLICATE_KEY:
                    msg = f"movie {command.movie_id} or one of its credits"
                    raise DuplicateRecordError(msg) from exc
                case MySQLErrorCode.MISSING_PARENT:
                    raise NotFoundError.cast_of(command.movie_id) from exc
                case _:
                    raise InvalidValueError(str(exc.orig)) from exc

    def _transaction(self, operation: Callable[[Connection], None]) -> None:
        def attempt() -> None:
            with self._engine.begin() as connection:
                operation(connection)

        self.RETRY_POLICY.run(attempt, is_retryable=self._is_conflict, on_retry=self._conflicts.add)

    @classmethod
    def _is_conflict(cls, exc: Exception) -> bool:
        return isinstance(exc, DBAPIError) and cls._error_code(exc) in MySQLErrorCode.retryable()

    @staticmethod
    def _error_code(exc: DBAPIError) -> int | None:
        return getattr(exc.orig, "errno", None)

    @staticmethod
    def _adjust_totals(
        connection: Connection, user_id: UserId, movie_id: MovieId, *, count: int, delta: float
    ) -> None:
        """The increments are atomic. A missing row means the transaction must not commit."""
        params = {"count": count, "delta": delta}
        moved = connection.execute(
            MySQLQueries.ADJUST_MOVIE_TOTALS, {**params, "movie_id": movie_id}
        )
        if not moved.rowcount:
            raise NotFoundError.movie(movie_id)
        updated = connection.execute(
            MySQLQueries.ADJUST_USER_TOTALS, {**params, "user_id": user_id}
        )
        if not updated.rowcount:
            raise NotFoundError.user(user_id)

    @staticmethod
    def _locked_rating(connection: Connection, user_id: UserId, movie_id: MovieId) -> float:
        current = connection.execute(
            MySQLQueries.LOCK_RATING, {"user_id": user_id, "movie_id": movie_id}
        ).scalar()
        if current is None:
            raise NotFoundError.rating(user_id, movie_id)
        return float(current)

    @staticmethod
    def _movie_params(command: AddMovieCommand) -> dict[str, object]:
        return {
            "movie_id": command.movie_id,
            "title": command.title,
            "language": command.original_language,
            "released": command.release_date,
        }

    @staticmethod
    def _genre_params(command: AddMovieCommand) -> list[dict[str, object]]:
        return [{"id": genre.genre_id, "name": genre.name} for genre in command.genres]

    @staticmethod
    def _movie_genre_params(command: AddMovieCommand) -> list[dict[str, object]]:
        return [{"m": command.movie_id, "g": genre.genre_id} for genre in command.genres]

    @staticmethod
    def _cast_params(command: AddMovieCommand) -> list[dict[str, object]]:
        return [
            {
                "credit_id": credit.credit_id,
                "movie_id": command.movie_id,
                "person_id": credit.person_id,
                "character": credit.character,
                "order": credit.order,
            }
            for credit in command.cast
        ]
