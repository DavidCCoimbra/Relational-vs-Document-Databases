from __future__ import annotations

import time
from typing import TYPE_CHECKING, override

from reldoc.tuning.indexes.contracts.IIndexManager import IIndexManager
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog

if TYPE_CHECKING:
    from collections.abc import Collection

    from pymongo.database import Database

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument


class MongoIndexManager(IIndexManager):
    def __init__(self, database: Database[MongoDocument]) -> None:
        self._database = database

    @override
    def current(self) -> set[str]:
        return set(self._existing())

    @override
    def set_groups(self, numbers: Collection[int]) -> float:
        wanted = {
            index.name: index for group in IndexCatalog.selected(numbers) for index in group.mongo
        }
        existing = self._existing()
        start = time.perf_counter()
        for name, collection in existing.items():
            if name not in wanted:
                self._database[collection].drop_index(name)
        for name, index in wanted.items():
            if name not in existing:
                self._database[index.collection].create_index(list(index.keys), name=name)
        return time.perf_counter() - start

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

    def _existing(self) -> dict[str, str]:
        return {
            index["name"]: collection
            for collection in self._database.list_collection_names()
            for index in self._database[collection].list_indexes()
            if index["name"].startswith(IndexCatalog.PREFIX)
        }
