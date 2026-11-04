from __future__ import annotations

from typing import TYPE_CHECKING, override

import pytest

from reldoc.extras.benchmark.thresholds.BatchSizeSweep import BatchSizeSweep
from reldoc.extras.benchmark.thresholds.dtos.BatchSampleDto import BatchSampleDto
from reldoc.extras.benchmark.thresholds.ScaleChoice import ScaleChoice
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.core.errors.PipelineError import PipelineError
from reldoc.framework.etl.contracts.ILoader import ILoader

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from reldoc.framework.etl.contracts.TableSet import TableSet

# --- ScaleChoice ------------------------------------------------------------


def test_a_tie_goes_to_the_smallest_value() -> None:
    assert ScaleChoice.lowest_median({500: [1.0, 2.0, 3.0], 100: [2.0], 900: [5.0]}) == 100


def test_the_cutoff_minimises_the_total_time() -> None:
    sequential = {100: [1.0], 1_000: [10.0], 5_000: [50.0]}
    parallel = {100: [3.0], 1_000: [4.0], 5_000: [12.0]}
    assert ScaleChoice.best_cutoff(sequential, parallel) == 1_000


# --- BatchSizeSweep ---------------------------------------------------------


class FakeLoader(ILoader):
    def __init__(self, loaded: int) -> None:
        self._loaded = loaded

    @property
    @override
    def target(self) -> Target:
        return Target.MYSQL

    @override
    def prepare(self, tables: TableSet) -> None: ...

    @override
    def load(self) -> Mapping[str, int]:
        return {"movies": self._loaded}

    @override
    def count(self) -> Mapping[str, int]:
        return {"movies": self._loaded}

    @override
    def expected_counts(self, tables: TableSet) -> Mapping[str, int]:
        return {"movies": 3}

    @override
    def finish(self) -> None:
        self.finished = True


def test_the_sweep_saves_after_every_sample_and_alternates_the_targets() -> None:
    seen: list[int] = []

    def saved(samples: Sequence[BatchSampleDto]) -> None:
        seen.append(len(samples))

    sweep = BatchSizeSweep(lambda *_: FakeLoader(3), pause=lambda: None, on_sample=saved)
    samples = sweep.run(
        {}, targets=Target.all(), batch_sizes=[10, 20], worker_modes=[1], rounds=2, seed=1
    )
    assert seen == list(range(1, 9))
    assert [s.target for s in samples if s.round_index == 0 and s.position == 0] == [
        Target.all()[0]
    ] * 2
    assert [s.target for s in samples if s.round_index == 1 and s.position == 0] == [
        Target.all()[-1]
    ] * 2


def test_a_short_load_is_refused() -> None:
    sweep = BatchSizeSweep(lambda *_: FakeLoader(2), pause=lambda: None)
    with pytest.raises(PipelineError, match="wrong counts"):
        sweep.run({}, targets=Target.all(), batch_sizes=[10], worker_modes=[1], rounds=1, seed=1)


def batch(target: Target, size: int, seconds: float, workers: int = 1) -> BatchSampleDto:
    return BatchSampleDto(0, size, workers, target, 0, int(seconds * 1e9))


def test_the_best_size_is_per_target_or_common() -> None:
    samples = [
        batch(Target.MYSQL, 100, 1.0),
        batch(Target.MYSQL, 200, 3.0),
        batch(Target.MONGO, 100, 5.0),
        batch(Target.MONGO, 200, 2.0),
        batch(Target.MONGO, 100, 0.1, workers=4),
    ]
    assert BatchSizeSweep.best(samples, workers=1, target=Target.MYSQL) == 100
    assert BatchSizeSweep.best(samples, workers=1, target=Target.MONGO) == 200
    assert BatchSizeSweep.best(samples, workers=1) == 200
