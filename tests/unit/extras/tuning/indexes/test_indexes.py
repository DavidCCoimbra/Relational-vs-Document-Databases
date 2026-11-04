from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.extras.tuning.indexes.IndexBuildTimer import IndexBuildTimer
from reldoc.tuning.indexes.contracts.IIndexManager import IIndexManager

if TYPE_CHECKING:
    from collections.abc import Collection


# --- IndexBuildTimer -----------------------------------------------------------


class FakeManager(IIndexManager):
    def __init__(self, seconds: list[float]) -> None:
        self._seconds = iter(seconds)
        self.calls: list[tuple[int, ...]] = []

    @override
    def set_groups(self, numbers: Collection[int]) -> float:
        self.calls.append(tuple(numbers))
        return next(self._seconds) if numbers else 0.0

    @override
    def current(self) -> set[str]:
        return set()

    @override
    def refresh_statistics(self) -> None: ...

    @override
    def size_bytes(self) -> int:
        return 0

    @override
    def data_bytes(self) -> int:
        return 0


def test_each_group_is_built_from_nothing_and_the_median_kept() -> None:
    manager = FakeManager([3.0, 1.0, 2.0])

    times = IndexBuildTimer.median_times(manager, [2], repeats=3)

    assert times == {"2": 2.0}
    assert manager.calls == [(), (2,), (), (2,), (), (2,), ()]
