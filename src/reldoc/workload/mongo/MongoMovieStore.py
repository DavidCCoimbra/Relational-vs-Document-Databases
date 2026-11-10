from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.workload.composition.ComposedStoreBase import ComposedStoreBase
from reldoc.workload.concurrency.ConflictCounter import ConflictCounter
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto
from reldoc.workload.mongo.MongoMovieReader import MongoMovieReader
from reldoc.workload.mongo.MongoMovieWriter import MongoMovieWriter
from reldoc.workload.mongo.MongoStoreProbe import MongoStoreProbe

if TYPE_CHECKING:
    from pymongo import MongoClient

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument


class MongoMovieStore(ComposedStoreBase):
    def __init__(
        self,
        client: MongoClient[MongoDocument],
        database_name: str,
        improvements: StoreImprovementsDto | None = None,
    ) -> None:
        improvements = improvements or StoreImprovementsDto()
        conflicts = ConflictCounter()
        database = client[database_name]
        super().__init__(
            MongoMovieReader(database, improvements),
            MongoMovieWriter(client, database, conflicts, improvements),
            MongoStoreProbe(database, conflicts),
        )
        self._client = client

    @override
    def close(self) -> None:
        self._client.close()
