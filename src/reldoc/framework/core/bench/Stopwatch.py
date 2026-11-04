from __future__ import annotations

from time import perf_counter_ns
from typing import TYPE_CHECKING, Self

if TYPE_CHECKING:
    from types import TracebackType


class Stopwatch:
    _NS_PER_MS = 1_000_000

    __slots__ = ("_start", "elapsed_ns")

    def __init__(self) -> None:
        self._start: int | None = None
        self.elapsed_ns: int = 0

    def __enter__(self) -> Self:
        self._start = perf_counter_ns()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._start is not None:
            self.elapsed_ns = perf_counter_ns() - self._start

    @property
    def elapsed_ms(self) -> float:
        return self.elapsed_ns / self._NS_PER_MS
