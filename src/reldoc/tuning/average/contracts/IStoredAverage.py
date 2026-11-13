from __future__ import annotations

from abc import ABC, abstractmethod


class IStoredAverage(ABC):
    @abstractmethod
    def apply(self) -> None: ...

    @abstractmethod
    def remove(self) -> None: ...
