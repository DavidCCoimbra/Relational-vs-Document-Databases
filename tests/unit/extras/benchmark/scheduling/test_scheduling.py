from __future__ import annotations

from collections import Counter

from reldoc.extras.benchmark.ingestion.dtos.IngestionTargetDto import IngestionTargetDto
from reldoc.extras.benchmark.scheduling.BatchSchedule import BatchSchedule
from reldoc.extras.benchmark.scheduling.IngestionSchedule import IngestionSchedule

# --- BatchSchedule -------------------------------------------------------------


def test_every_combination_appears_once_per_round() -> None:
    runs = BatchSchedule.build([100, 200], [1, 4], rounds=3, seed=1)
    for round_index in range(3):
        in_round = {(size, workers) for r, size, workers in runs if r == round_index}
        assert in_round == {(100, 1), (100, 4), (200, 1), (200, 4)}


# --- IngestionSchedule ---------------------------------------------------------


TARGETS = IngestionTargetDto.databases()


def test_ingestion_warms_up_every_mode_unmeasured() -> None:
    runs = IngestionSchedule.build(TARGETS, [4], blocks=2, warmup=1, seed=1)
    warmup = [run for run in runs if not run.measured]
    assert [run.workers for run in warmup] == [1, 4]
    assert all(run.block == -1 for run in warmup)


def test_ingestion_alternates_sequential_and_parallel_per_block() -> None:
    runs = list(IngestionSchedule.build(TARGETS, [4], blocks=2, warmup=0, seed=1))
    assert [run.workers for run in runs] == [1, 4, 4, 1]


def test_ingestion_puts_each_target_first_half_of_the_time_in_each_mode() -> None:
    runs = IngestionSchedule.build(TARGETS, [2, 4], blocks=4, warmup=0, seed=3)
    for workers in (1, 2, 4):
        firsts = Counter(run.targets[0] for run in runs if run.workers == workers)
        assert len(set(firsts.values())) == 1


def test_ingestion_without_parallel_modes_rotates_the_targets() -> None:
    runs = IngestionSchedule.build(TARGETS, [], blocks=2, warmup=0, seed=1)
    assert [run.targets for run in runs] == [TARGETS, TARGETS[::-1]]


def test_ingestion_is_repeatable_from_the_seed() -> None:
    first = IngestionSchedule.build(TARGETS, [2, 4, 8], blocks=4, warmup=1, seed=9)
    assert first == IngestionSchedule.build(TARGETS, [2, 4, 8], blocks=4, warmup=1, seed=9)
