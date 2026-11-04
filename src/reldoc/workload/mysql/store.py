"""The MySQL adapter of `MovieStore` (ADR 0014)."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from bda.workload.conflicts import ConflictCounter
from bda.workload.improvements import StoreImprovements
from bda.workload.mysql.probe import MySQLProbe
from bda.workload.mysql.reads import MySQLReads
from bda.workload.mysql.writes import MySQLWrites
from bda.workload.probe import ProbedStore

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine


class MySQLMovieStore(MySQLReads, MySQLWrites, MySQLProbe, ProbedStore):
    """Reads use their own autocommit engine: a single statement needs no transaction."""

    def __init__(
        self,
        engine: Engine,
        read_engine: Engine,
        improvements: StoreImprovements | None = None,
    ) -> None:
        self._improvements = improvements or StoreImprovements()
        self._engine = engine
        self._read_engine = read_engine
        self._conflicts = ConflictCounter()

    @override
    def close(self) -> None:
        self._engine.dispose()
        self._read_engine.dispose()
