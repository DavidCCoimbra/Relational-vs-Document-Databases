from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.workload.composition.ComposedStoreBase import ComposedStoreBase
from reldoc.workload.concurrency.ConflictCounter import ConflictCounter
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto
from reldoc.workload.mysql.MySQLMovieReader import MySQLMovieReader
from reldoc.workload.mysql.MySQLMovieWriter import MySQLMovieWriter
from reldoc.workload.mysql.MySQLStoreProbe import MySQLStoreProbe

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine


class MySQLMovieStore(ComposedStoreBase):
    """Reads use their own autocommit engine: a single statement needs no transaction."""

    def __init__(
        self, engine: Engine, read_engine: Engine, improvements: StoreImprovementsDto | None = None
    ) -> None:
        conflicts = ConflictCounter()
        super().__init__(
            MySQLMovieReader(read_engine, improvements or StoreImprovementsDto()),
            MySQLMovieWriter(engine, conflicts),
            MySQLStoreProbe(engine, read_engine, conflicts),
        )
        self._engines = (engine, read_engine)

    @override
    def close(self) -> None:
        for engine in self._engines:
            engine.dispose()
