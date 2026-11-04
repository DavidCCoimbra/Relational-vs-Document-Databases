from __future__ import annotations

from abc import ABC, abstractmethod


class ILoadObserver(ABC):
    @abstractmethod
    def planned(self, target: str, table: str, rows: int) -> None: ...

    @abstractmethod
    def written(self, target: str, table: str, rows: int) -> None: ...
