from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Collection


class IIndexManager(ABC):
    @abstractmethod
    def set_groups(self, numbers: Collection[int]) -> float: ...

    @abstractmethod
    def current(self) -> set[str]: ...

    @abstractmethod
    def refresh_statistics(self) -> None: ...

    @abstractmethod
    def size_bytes(self) -> int: ...

    @abstractmethod
    def data_bytes(self) -> int: ...
