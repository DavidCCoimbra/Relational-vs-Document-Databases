from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Collection


class IIndexManager(ABC):
    @abstractmethod
    def set_groups(self, numbers: Collection[int]) -> float:
        """Leaves exactly these groups in place. Returns the seconds it took."""

    @abstractmethod
    def current(self) -> set[str]: ...

    @abstractmethod
    def refresh_statistics(self) -> None:
        """Brings sizes and the optimizer's statistics up to date: it changes what plans choose."""

    @abstractmethod
    def size_bytes(self) -> int:
        """All indexes, those from the schema included, as last refreshed."""

    @abstractmethod
    def data_bytes(self) -> int: ...
