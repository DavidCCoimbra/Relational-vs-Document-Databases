from __future__ import annotations

from typing import override

from reldoc.framework.etl.contracts.ILoadObserver import ILoadObserver


class NullLoadObserver(ILoadObserver):
    @override
    def planned(self, target: str, table: str, rows: int) -> None: ...

    @override
    def written(self, target: str, table: str, rows: int) -> None: ...
