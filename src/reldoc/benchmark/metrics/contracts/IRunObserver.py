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

    @abstractmethod
    def progress(self, phase: str, done: int, total: int) -> None: ...

    @abstractmethod
    def work(self, target: str, kind: str, *, read: int | None, returned: int | None) -> None: ...
