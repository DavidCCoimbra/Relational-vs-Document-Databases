"""Writes in MySQL: explicit SQL (ADRs 0013, 0014 and 0019)."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from sqlalchemy.exc import DBAPIError, IntegrityError

from bda.core.errors import DuplicateRatingError, DuplicateRecordError, NotFoundError
from bda.workload.mysql import queries
from bda.workload.retry import RetryPolicy
from bda.workload.store import MovieStore

if TYPE_CHECKING:
    from collections.abc import Callable

    from sqlalchemy.engine import Connection, Engine

    from bda.workload.conflicts import ConflictCounter
    from bda.workload.model import MovieId, NewMovie, NewRating, Rating, UserId


_DUPLICATE_KEY = 1062
_LOCK_WAIT_TIMEOUT = 1205
_DEADLOCK = 1213
_RETRYABLE_ERRORS = {_LOCK_WAIT_TIMEOUT, _DEADLOCK}
_RETRY_POLICY = RetryPolicy()


def _is_conflict(exc: Exception) -> bool:
    return isinstance(exc, DBAPIError) and getattr(exc.orig, "errno", None) in _RETRYABLE_ERRORS


def _adjust_totals(
    connection: Connection, user_id: UserId, movie_id: MovieId, *, count: int, delta: float
) -> None:
    """The increments are atomic. A missing row means the transaction must not commit."""
    params = {"count": count, "delta": delta}
    moved = connection.execute(queries.ADJUST_MOVIE_TOTALS, {**params, "movie_id": movie_id})
    if not moved.rowcount:
        msg = f"movie {movie_id}"
        raise NotFoundError(msg)
    updated = connection.execute(queries.ADJUST_USER_TOTALS, {**params, "user_id": user_id})
    if not updated.rowcount:
        msg = f"user {user_id}"
        raise NotFoundError(msg)


def _locked_rating(connection: Connection, user_id: UserId, movie_id: MovieId) -> float:
    current = connection.execute(
        queries.LOCK_RATING, {"user_id": user_id, "movie_id": movie_id}
    ).scalar()
    if current is None:
        msg = f"rating of user {user_id} for movie {movie_id}"
        raise NotFoundError(msg)
    return float(current)


def _movie_params(movie: NewMovie) -> dict[str, object]:
    return {
        "movie_id": movie.movie_id,
        "title": movie.title,
        "language": movie.original_language,
        "released": movie.release_date,
    }


def _genre_params(movie: NewMovie) -> list[dict[str, object]]:
    return [{"id": genre.genre_id, "name": genre.name} for genre in movie.genres]


def _movie_genre_params(movie: NewMovie) -> list[dict[str, object]]:
    return [{"m": movie.movie_id, "g": genre.genre_id} for genre in movie.genres]


def _cast_params(movie: NewMovie) -> list[dict[str, object]]:
    return [
        {
            "credit_id": credit.credit_id,
            "movie_id": movie.movie_id,
            "person_id": credit.person_id,
            "character": credit.character,
            "order": credit.order,
        }
        for credit in movie.cast
    ]


class MySQLWrites(MovieStore):
    """W1 to W4 in MySQL: each operation is one transaction, retried after a deadlock."""

    _engine: Engine
    _conflicts: ConflictCounter

    def _transaction(self, operation: Callable[[Connection], None]) -> None:
        def attempt() -> None:
            with self._engine.begin() as connection:
                operation(connection)

        _RETRY_POLICY.run(attempt, is_retryable=_is_conflict, on_retry=self._conflicts.add)

    @override
    def add_user(self, user_id: UserId) -> None:
        try:
            with self._engine.begin() as connection:
                connection.execute(queries.ADD_USER, {"id": user_id})
        except IntegrityError as exc:
            msg = f"user {user_id}"
            raise DuplicateRecordError(msg) from exc

    @override
    def rate_movie(self, rating: NewRating) -> None:
        params = {
            "user_id": rating.user_id,
            "movie_id": rating.movie_id,
            "rating": rating.score.value,
            "rated_at": rating.stored_at.replace(tzinfo=None),
        }
        try:

            def operation(connection: Connection) -> None:
                # Totals first: the insert's foreign keys take shared
                # locks on the movie and user, and two
                # clients upgrading those to exclusive for the same movie is a deadlock.
                _adjust_totals(
                    connection, rating.user_id, rating.movie_id, count=1, delta=rating.score.value
                )
                connection.execute(queries.INSERT_RATING, params)

            self._transaction(operation)
        except IntegrityError as exc:
            errno = getattr(exc.orig, "errno", None)
            if errno == _DUPLICATE_KEY:
                raise DuplicateRatingError(str(params["user_id"])) from exc
            msg = f"user {rating.user_id} or movie {rating.movie_id}"
            raise NotFoundError(msg) from exc

    @override
    def update_rating(self, user_id: UserId, movie_id: MovieId, rating: Rating) -> None:
        def operation(connection: Connection) -> None:
            current = _locked_rating(connection, user_id, movie_id)
            connection.execute(
                queries.UPDATE_RATING,
                {"rating": rating.value, "user_id": user_id, "movie_id": movie_id},
            )
            _adjust_totals(connection, user_id, movie_id, count=0, delta=rating.value - current)

        self._transaction(operation)

    @override
    def delete_rating(self, user_id: UserId, movie_id: MovieId) -> None:
        def operation(connection: Connection) -> None:
            current = _locked_rating(connection, user_id, movie_id)
            connection.execute(
                queries.DELETE_RATING,
                {"user_id": user_id, "movie_id": movie_id},
            )
            _adjust_totals(connection, user_id, movie_id, count=-1, delta=-current)

        self._transaction(operation)

    @override
    def delete_user(self, user_id: UserId) -> None:
        """The cascade removes the ratings but not their effect on the movie totals (ADR 0013).

        So one statement updates the totals first, through the `(user_id, movie_id)` key, and a
        deadlock is retried.
        """

        def operation(connection: Connection) -> None:
            connection.execute(
                queries.SUBTRACT_USER_RATINGS_FROM_MOVIES,
                {"user_id": user_id},
            )
            deleted = connection.execute(queries.DELETE_USER, {"user_id": user_id})
            if not deleted.rowcount:
                msg = f"user {user_id}"
                raise NotFoundError(msg)

        self._transaction(operation)

    @override
    def add_movie(self, movie: NewMovie) -> None:
        def operation(connection: Connection) -> None:
            connection.execute(queries.INSERT_MOVIE, _movie_params(movie))
            if movie.genres:
                connection.execute(queries.INSERT_GENRE, _genre_params(movie))
                connection.execute(queries.INSERT_MOVIE_GENRE, _movie_genre_params(movie))
            if movie.cast:
                connection.execute(queries.INSERT_CAST_CREDIT, _cast_params(movie))

        try:
            self._transaction(operation)
        except IntegrityError as exc:
            if getattr(exc.orig, "errno", None) == _DUPLICATE_KEY:
                msg = f"movie {movie.movie_id} or one of its credits"
                raise DuplicateRecordError(msg) from exc
            msg = f"a person in the cast of movie {movie.movie_id}"
            raise NotFoundError(msg) from exc
