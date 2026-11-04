from __future__ import annotations

import time
from typing import TYPE_CHECKING, override

from sqlalchemy import text

from reldoc.tuning.indexes.contracts.IIndexManager import IIndexManager
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog

if TYPE_CHECKING:
    from collections.abc import Collection

    from sqlalchemy.engine import Engine


class MySQLIndexManager(IIndexManager):
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @override
    def current(self) -> set[str]:
        return set(self._existing())

    @override
    def set_groups(self, numbers: Collection[int]) -> float:
        wanted = {
            index.name: index for group in IndexCatalog.selected(numbers) for index in group.mysql
        }
        existing = self._existing()
        start = time.perf_counter()
        with self._engine.begin() as connection:
            for name, table in existing.items():
                if name not in wanted:
                    connection.execute(text(f"ALTER TABLE {table} DROP INDEX {name}"))
            for name, index in wanted.items():
                if name not in existing:
                    connection.execute(
                        text(f"ALTER TABLE {index.table} ADD {index.kind} {name} ({index.columns})")
                    )
        return time.perf_counter() - start

    @override
    def refresh_statistics(self) -> None:
        with self._engine.connect() as connection:
            tables = connection.execute(
                text(
                    "SELECT TABLE_NAME FROM information_schema.TABLES"
                    " WHERE TABLE_SCHEMA = DATABASE() AND TABLE_TYPE = 'BASE TABLE'"
                )
            ).all()
            for table in tables:
                connection.execute(text(f"ANALYZE TABLE {table[0]}")).all()
            connection.rollback()

    @override
    def size_bytes(self) -> int:
        return self._schema_total("INDEX_LENGTH")

    @override
    def data_bytes(self) -> int:
        return self._schema_total("DATA_LENGTH")

    @staticmethod
    def like_prefix() -> str:
        return IndexCatalog.PREFIX.replace("_", "\\_") + "%"

    def _existing(self) -> dict[str, str]:
        query = text(
            "SELECT DISTINCT INDEX_NAME, TABLE_NAME FROM information_schema.STATISTICS"
            " WHERE TABLE_SCHEMA = DATABASE() AND INDEX_NAME LIKE :prefix"
        )
        with self._engine.connect() as connection:
            rows = connection.execute(query, {"prefix": self.like_prefix()}).all()
        return {row[0]: row[1] for row in rows}

    def _schema_total(self, column: str) -> int:
        """`information_schema_stats_expiry = 0` makes MySQL report the current sizes."""
        with self._engine.connect() as connection:
            connection.execute(text("SET SESSION information_schema_stats_expiry = 0"))
            total = connection.execute(
                text(
                    f"SELECT SUM({column}) FROM information_schema.TABLES"  # noqa: S608 - fixed column names
                    " WHERE TABLE_SCHEMA = DATABASE()"
                )
            ).scalar()
            connection.rollback()
        return int(total or 0)
