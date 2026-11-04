from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from sqlalchemy import text

from reldoc.framework.core.errors.NotFoundError import NotFoundError
from reldoc.workload.concurrency.Contention import Contention
from reldoc.workload.contracts.IStoreProbe import IStoreProbe

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine

    from reldoc.workload.concurrency.ConflictCounter import ConflictCounter
    from reldoc.workload.model.Ids import MovieId


class MySQLStoreProbe(IStoreProbe):
    MOVIE_CHILD_TABLES: ClassVar[tuple[str, ...]] = (
        "cast_credits",
        "crew_credits",
        "movie_genres",
        "movie_companies",
        "movie_keywords",
    )

    def __init__(self, engine: Engine, read_engine: Engine, conflicts: ConflictCounter) -> None:
        self._engine = engine
        self._read_engine = read_engine
        self._conflicts = conflicts

    @override
    def total_mismatches(self) -> int:
        query = text(
            "SELECT"
            " (SELECT COUNT(*) FROM movies m LEFT JOIN"
            "  (SELECT movie_id, COUNT(*) c, SUM(rating) s FROM ratings GROUP BY movie_id) r"
            "  ON r.movie_id = m.movie_id"
            "  WHERE m.rating_count <> COALESCE(r.c, 0) OR m.rating_sum <> COALESCE(r.s, 0))"
            " + (SELECT COUNT(*) FROM users u LEFT JOIN"
            "  (SELECT user_id, COUNT(*) c, SUM(rating) s FROM ratings GROUP BY user_id) r"
            "  ON r.user_id = u.user_id"
            "  WHERE u.rating_count <> COALESCE(r.c, 0) OR u.rating_sum <> COALESCE(r.s, 0))"
        )
        with self._read_engine.connect() as connection:
            return int(connection.execute(query).scalar_one())

    @override
    def contention(self) -> Contention:
        with self._read_engine.connect() as connection:
            rows = connection.execute(text("SHOW GLOBAL STATUS LIKE 'Innodb_row_lock_%'")).all()
        status: dict[str, str] = {row[0]: row[1] for row in rows}
        return Contention(
            self._conflicts.value(),
            lock_waits=int(status["Innodb_row_lock_waits"]),
            lock_wait_ms=int(status["Innodb_row_lock_time"]),
        )

    @override
    def movie_rating_count(self, movie_id: MovieId) -> int:
        with self._read_engine.connect() as connection:
            value = connection.execute(
                text("SELECT rating_count FROM movies WHERE movie_id = :id"), {"id": movie_id}
            ).scalar()
        if value is None:
            msg = f"movie {movie_id}"
            raise NotFoundError(msg)
        return int(value)

    @override
    def set_rating_count_unsafely(self, movie_id: MovieId, value: int) -> None:
        with self._engine.begin() as connection:
            connection.execute(
                text("UPDATE movies SET rating_count = :value WHERE movie_id = :id"),
                {"value": value, "id": movie_id},
            )

    @override
    def increment_rating_count(self, movie_id: MovieId) -> None:
        with self._engine.begin() as connection:
            connection.execute(
                text("UPDATE movies SET rating_count = rating_count + 1 WHERE movie_id = :id"),
                {"id": movie_id},
            )

    @override
    def delete_movie(self, movie_id: MovieId) -> None:
        with self._engine.begin() as connection:
            for table in self.MOVIE_CHILD_TABLES:
                connection.execute(
                    text(f"DELETE FROM {table} WHERE movie_id = :id"),  # noqa: S608 - fixed names
                    {"id": movie_id},
                )
            connection.execute(text("DELETE FROM movies WHERE movie_id = :id"), {"id": movie_id})

    @override
    def connect(self) -> None:
        for engine in (self._engine, self._read_engine):
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
