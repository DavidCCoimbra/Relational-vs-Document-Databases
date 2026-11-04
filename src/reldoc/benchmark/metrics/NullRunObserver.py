from __future__ import annotations

from typing import override

from reldoc.benchmark.metrics.contracts.IRunObserver import IRunObserver


class NullRunObserver(IRunObserver):
    @override
    def run_started(self, target: str, choice: str, clients: int) -> None: ...

    @override
    def run_finished(self, target: str, choice: str) -> None: ...

    @override
    def operation(self, target: str, kind: str, seconds: float, *, failed: bool) -> None: ...

    @override
    def transactions_retried(self, target: str, count: int) -> None: ...

    @override
    def progress(self, phase: str, done: int, total: int) -> None: ...

    @override
    def work(self, target: str, kind: str, *, read: int | None, returned: int | None) -> None: ...
