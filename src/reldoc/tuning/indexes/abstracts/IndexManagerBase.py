from __future__ import annotations

import time
from abc import abstractmethod
from typing import TYPE_CHECKING, override

from reldoc.tuning.indexes.contracts.IIndexManager import IIndexManager
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog

if TYPE_CHECKING:
    from collections.abc import Collection
    from contextlib import AbstractContextManager

    from reldoc.tuning.indexes.dtos.IndexGroupDto import IndexGroupDto
    from reldoc.tuning.indexes.dtos.MongoIndexDto import MongoIndexDto
    from reldoc.tuning.indexes.dtos.MySQLIndexDto import MySQLIndexDto


class IndexManagerBase[IndexT: MySQLIndexDto | MongoIndexDto, SessionT](IIndexManager):
    @override
    def set_groups(self, numbers: Collection[int]) -> float:
        wanted = {
            index.name: index
            for group in IndexCatalog.selected(numbers)
            for index in self._indexes(group)
        }
        existing = self._existing()
        start = time.perf_counter()
        with self._session() as session:
            for name, place in existing.items():
                if name not in wanted:
                    self._drop(session, name, place)
            for name, index in wanted.items():
                if name not in existing:
                    self._create(session, index)
        return time.perf_counter() - start

    @abstractmethod
    def _indexes(self, group: IndexGroupDto) -> tuple[IndexT, ...]: ...

    @abstractmethod
    def _existing(self) -> dict[str, str]:
        """Each index tuning owns -> the table or collection it is on."""

    @abstractmethod
    def _session(self) -> AbstractContextManager[SessionT]: ...

    @abstractmethod
    def _drop(self, session: SessionT, name: str, place: str) -> None: ...

    @abstractmethod
    def _create(self, session: SessionT, index: IndexT) -> None: ...
