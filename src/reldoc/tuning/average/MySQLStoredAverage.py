from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from sqlalchemy import text

from reldoc.tuning.average.contracts.IStoredAverage import IStoredAverage
from reldoc.workload.improvements.StoredAverageSchema import StoredAverageSchema

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine


class MySQLStoredAverage(IStoredAverage):
    """A generated column: MySQL keeps it right, with no change to the writes."""

    FIELD: ClassVar[str] = StoredAverageSchema.FIELD
    INDEX: ClassVar[str] = StoredAverageSchema.MYSQL_INDEX

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @override
    def apply(self) -> None:
        if self._present():
            return
        with self._engine.begin() as connection:
            connection.execute(
                text(
                    f"ALTER TABLE movies ADD COLUMN {self.FIELD} DOUBLE GENERATED ALWAYS AS"
                    " (CAST(rating_sum AS DOUBLE) / NULLIF(rating_count, 0)) VIRTUAL,"
                    f" ADD INDEX {self.INDEX} ({self.FIELD} DESC, movie_id)"
                )
            )

    @override
    def remove(self) -> None:
        if not self._present():
            return
        with self._engine.begin() as connection:
            connection.execute(
                text(f"ALTER TABLE movies DROP INDEX {self.INDEX}, DROP COLUMN {self.FIELD}")
            )

    def _present(self) -> bool:
        query = text(
            "SELECT COUNT(*) FROM information_schema.COLUMNS"
            " WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'movies' AND COLUMN_NAME = :field"
        )
        with self._engine.connect() as connection:
            return bool(connection.execute(query, {"field": self.FIELD}).scalar())
