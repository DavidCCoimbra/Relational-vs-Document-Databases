from __future__ import annotations

import threading
from typing import TYPE_CHECKING

import pytest

from reldoc.framework.etl.batches.BatchWriter import BatchWriter
from reldoc.framework.etl.batches.dtos.TablePlanDto import Row, TablePlanDto

if TYPE_CHECKING:
    from collections.abc import Sequence


def rows(n: int) -> list[Row]:
    return [{"id": i} for i in range(n)]


class Recorder:
    """A fake driver: remembers every batch it receives, from any thread."""

    def __init__(self) -> None:
        self.batches: list[tuple[str, int]] = []
        self._lock = threading.Lock()

    def __call__(self, name: str, batch: Sequence[Row]) -> None:
        with self._lock:
            self.batches.append((name, len(batch)))


def test_rows_are_written_in_batches_of_the_given_size() -> None:
    recorder = Recorder()

    BatchWriter(recorder, batch_size=4, workers=1).write_levels(
        [[TablePlanDto("movies", rows(10))]]
    )

    assert recorder.batches == [("movies", 4), ("movies", 4), ("movies", 2)]


def test_returns_the_rows_written_per_table() -> None:
    writer = BatchWriter(Recorder(), batch_size=3, workers=1)

    written = writer.write_levels(
        [
            [TablePlanDto("movies", rows(5)), TablePlanDto("people", rows(2))],
            [TablePlanDto("cast", [])],
        ]
    )

    assert written == {"movies": 5, "people": 2, "cast": 0}


def test_a_level_only_starts_after_the_previous_one() -> None:
    recorder = Recorder()

    BatchWriter(recorder, batch_size=1, workers=4).write_levels(
        [[TablePlanDto("movies", rows(20))], [TablePlanDto("ratings", rows(20))]]
    )

    names = [name for name, _ in recorder.batches]
    assert names == ["movies"] * 20 + ["ratings"] * 20


def test_in_parallel_every_batch_is_written_once() -> None:
    recorder = Recorder()

    BatchWriter(recorder, batch_size=7, workers=4).write_levels(
        [[TablePlanDto("a", rows(50)), TablePlanDto("b", rows(30))]]
    )

    assert sum(n for name, n in recorder.batches if name == "a") == 50
    assert sum(n for name, n in recorder.batches if name == "b") == 30


def test_in_parallel_a_failure_stops_the_load_and_is_raised() -> None:
    calls: list[int] = []

    def write(_name: str, _batch: Sequence[Row]) -> None:
        calls.append(1)
        raise RuntimeError("database down")

    with pytest.raises(RuntimeError, match="database down"):
        BatchWriter(write, batch_size=1, workers=4).write_levels([[TablePlanDto("a", rows(100))]])

    assert len(calls) < 100
