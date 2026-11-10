from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.extras.benchmark.batches.BatchSizeSweep import BatchSizeSweep
from reldoc.extras.benchmark.batches.dtos.BatchSampleDto import BatchSampleDto
from reldoc.framework.core.config.enums.Target import Target
from reldoc.framework.etl.contracts.ILoader import ILoader

if TYPE_CHECKING:
    from collections.abc import Mapping

    from reldoc.framework.etl.contracts.TableSet import TableSet


class FakeLoader(ILoader):
    def __init__(self, target: Target) -> None:
        self._target = target

    @property
    @override
    def target(self) -> Target:
        return self._target

    @override
    def prepare(self, tables: TableSet) -> None:
        pass

    @override
    def load(self) -> Mapping[str, int]:
        return {"movies": 3}

    @override
    def count(self) -> Mapping[str, int]:
        return {"movies": 3}

    @override
    def expected_counts(self, tables: TableSet) -> Mapping[str, int]:
        return {"movies": 3}

    @override
    def finish(self) -> None:
        pass


def test_every_size_is_loaded_in_both_databases_each_round() -> None:
    loads: list[tuple[Target, int]] = []

    def factory(target: Target, size: int) -> ILoader:
        loads.append((target, size))
        return FakeLoader(target)

    samples = BatchSizeSweep(factory, pause=lambda: None).run(
        {}, targets=Target.all(), batch_sizes=[100, 1_000], rounds=2, seed=1
    )

    assert len(samples) == 2 * 2 * 2
    assert sorted(loads) == sorted(
        (target, size) for _ in range(2) for size in (100, 1_000) for target in Target.all()
    )
    assert {s.position for s in samples} == {0, 1}


def sample(target: Target, size: int, seconds: float) -> BatchSampleDto:
    return BatchSampleDto(0, size, target, 0, int(seconds * 1e9))


def test_the_best_size_has_the_lowest_median_for_each_database() -> None:
    samples = [
        sample(Target.MYSQL, 1_000, 24),
        sample(Target.MYSQL, 10_000, 19),
        sample(Target.MYSQL, 10_000, 20),
        sample(Target.MONGO, 10_000, 4.2),
        sample(Target.MONGO, 25_000, 4.0),
    ]

    assert BatchSizeSweep.medians_s(samples)["mysql"] == {1_000: 24.0, 10_000: 19.5}
    assert BatchSizeSweep.best(samples) == {"mysql": 10_000, "mongo": 25_000}
