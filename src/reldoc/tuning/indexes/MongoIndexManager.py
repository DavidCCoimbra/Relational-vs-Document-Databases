from __future__ import annotations

from contextlib import nullcontext
from typing import TYPE_CHECKING, override

from pymongo.database import Database

from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument
from reldoc.tuning.indexes.abstracts.IndexManagerBase import IndexManagerBase
from reldoc.tuning.indexes.dtos.MongoIndexDto import MongoIndexDto
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog

if TYPE_CHECKING:
    from contextlib import AbstractContextManager

    from reldoc.tuning.indexes.dtos.IndexGroupDto import IndexGroupDto


class MongoIndexManager(IndexManagerBase[MongoIndexDto, Database[MongoDocument]]):
    def __init__(self, database: Database[MongoDocument]) -> None:
        self._database = database

    @override
    def current(self) -> set[str]:
        return set(self._existing())

    @override
    def refresh_statistics(self) -> None:
        """Nothing to do: `dbStats` is always current, and the planner keeps no statistics; only a
        cache of plans, which the loader clears after each load."""

    @override
    def size_bytes(self) -> int:
        return int(self._database.command("dbStats")["indexSize"])

    @override
    def data_bytes(self) -> int:
        return int(self._database.command("dbStats")["storageSize"])

    @override
    def _indexes(self, group: IndexGroupDto) -> tuple[MongoIndexDto, ...]:
        return group.mongo

    @override
    def _existing(self) -> dict[str, str]:
        return {
            index["name"]: collection
            for collection in self._database.list_collection_names()
            for index in self._database[collection].list_indexes()
            if index["name"].startswith(IndexCatalog.PREFIX)
        }

    @override
    def _session(self) -> AbstractContextManager[Database[MongoDocument]]:
        return nullcontext(self._database)

    @override
    def _drop(self, session: Database[MongoDocument], name: str, place: str) -> None:
        session[place].drop_index(name)

    @override
    def _create(self, session: Database[MongoDocument], index: MongoIndexDto) -> None:
        session[index.collection].create_index(list(index.keys), name=index.name)
