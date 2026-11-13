from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from itertools import batched
from threading import Event, Lock
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from reldoc.framework.etl.batches.dtos.TablePlanDto import Row, TablePlanDto

type WriteBatch = Callable[[str, Sequence[Row]], None]


class BatchWriter:
    def __init__(
        self,
        write: WriteBatch,
        *,
        batch_size: int,
        workers: int,
    ) -> None:
        self._write_batch = write
        self._batch_size = batch_size
        self._workers = workers

    def write_levels(self, levels: Sequence[Sequence[TablePlanDto]]) -> dict[str, int]:
        written: dict[str, int] = {}
        for level in levels:
            tasks = [
                (plan.name, batch)
                for plan in level
                for batch in batched(plan.rows, self._batch_size, strict=False)
            ]
            if self._workers == 1 or len(tasks) == 1:
                self._write_in_sequence(tasks)
            else:
                self._write_in_parallel(tasks)
            written.update({plan.name: len(plan.rows) for plan in level})
        return written

    def _write_in_sequence(self, tasks: Sequence[tuple[str, Sequence[Row]]]) -> None:
        for name, batch in tasks:
            self._write_batch(name, batch)

    def _write_in_parallel(self, tasks: Sequence[tuple[str, Sequence[Row]]]) -> None:
        pending = iter(tasks)
        lock = Lock()
        failed = Event()

        def drain() -> None:
            while not failed.is_set():
                with lock:
                    task = next(pending, None)
                if task is None:
                    return
                try:
                    self._write_batch(*task)
                except BaseException:
                    failed.set()
                    raise

        with ThreadPoolExecutor(max_workers=self._workers - 1) as pool:
            forked = [pool.submit(drain) for _ in range(self._workers - 1)]
            try:
                drain()
            finally:
                for future in forked:
                    future.result()
