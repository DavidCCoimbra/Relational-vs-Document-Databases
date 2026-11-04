from __future__ import annotations

from abc import ABC, abstractmethod


class IRunObserver(ABC):
    @abstractmethod
    def run_started(self, target: str, choice: str, clients: int) -> None: ...

    @abstractmethod
    def run_finished(self, target: str, choice: str) -> None: ...

    @abstractmethod
    def operation(self, target: str, kind: str, seconds: float, *, failed: bool) -> None: ...

    @abstractmethod
    def transactions_retried(self, target: str, count: int) -> None: ...
