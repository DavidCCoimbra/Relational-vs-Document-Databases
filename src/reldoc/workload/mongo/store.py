"""The MongoDB adapter of `MovieStore` (ADR 0014)."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from bda.workload.conflicts import ConflictCounter
from bda.workload.improvements import StoreImprovements
from bda.workload.mongo.probe import MongoProbe
from bda.workload.mongo.reads import MongoReads
from bda.workload.mongo.writes import MongoWrites
from bda.workload.probe import ProbedStore

if TYPE_CHECKING:
    from pymongo import MongoClient
    from pymongo.database import Database

    from bda.infrastructure.mongo import MongoDocument


class MongoMovieStore(MongoReads, MongoWrites, MongoProbe, ProbedStore):
    def __init__(
        self,
        client: MongoClient[MongoDocument],
        database: str,
        improvements: StoreImprovements | None = None,
    ) -> None:
        self._improvements = improvements or StoreImprovements()
        self._client = client
        self._conflicts = ConflictCounter()
        self._database: Database[MongoDocument] = client[database]

    @override
    def close(self) -> None:
        self._client.close()
