from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from reldoc.benchmark.reporting.EngineStateReader import EngineStateReader

if TYPE_CHECKING:
    from collections.abc import Callable

    from reldoc.bootstrap.Workbench import Workbench


class EngineStateLog:
    def __init__(self, workbench: Workbench) -> None:
        self._workbench = workbench
        self.records: list[dict[str, Any]] = []

    def around[T](self, index: int, pause_s: float, call: Callable[[], T]) -> T:
        time.sleep(pause_s)
        before = EngineStateReader.state(self._workbench)
        result = call()
        self.records.append(
            {"run": index, "before": before, "after": EngineStateReader.state(self._workbench)}
        )
        return result
