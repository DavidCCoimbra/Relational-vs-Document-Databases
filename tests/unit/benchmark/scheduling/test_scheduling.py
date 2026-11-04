from __future__ import annotations

from collections import Counter

import pytest

from reldoc.benchmark.concurrency.MovieChoice import MovieChoice
from reldoc.benchmark.ingestion.IngestionTarget import IngestionTarget
from reldoc.benchmark.scheduling.BalancedOrder import BalancedOrder
from reldoc.benchmark.scheduling.BatchSchedule import BatchSchedule
from reldoc.benchmark.scheduling.ConcurrencySchedule import ConcurrencySchedule
from reldoc.benchmark.scheduling.IngestionSchedule import IngestionSchedule
from reldoc.benchmark.scheduling.StateSchedule import StateSchedule
from reldoc.framework.core.config.Target import Target

# --- BalancedOrder ----------------------------------------------------------


def test_an_odd_number_of_blocks_is_refused() -> None:
    with pytest.raises(ValueError, match="even"):
        BalancedOrder.require_even(3)


def test_odd_blocks_reverse_the_order() -> None:
    assert BalancedOrder.alternated([1, 2, 3], 0) == [1, 2, 3]
    assert BalancedOrder.alternated([1, 2, 3], 1) == [3, 2, 1]


def test_rotation_wraps_around() -> None:
    assert BalancedOrder.rotated([1, 2, 3], 4) == (2, 3, 1)


def test_run_seeds_stay_apart() -> None:
    assert BalancedOrder.run_seed(7, 0) == 8
    assert BalancedOrder.run_seed(7, 2) == 7 + 1 + 2 * BalancedOrder.SEED_STEP


# --- IngestionSchedule ------------------------------------------------------

TARGETS = IngestionTarget.databases()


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


# --- ConcurrencySchedule ----------------------------------------------------


def test_concurrency_warms_up_each_target_with_the_most_clients() -> None:
    runs = ConcurrencySchedule.build(Target.all(), [1, 8], list(MovieChoice), blocks=2, seed=5)
    warmup = [run for run in runs if not run.measured]
    assert [(run.target, run.clients) for run in warmup] == [(t, 8) for t in Target.all()]


def test_concurrency_runs_both_targets_with_the_same_seed_back_to_back() -> None:
    runs = ConcurrencySchedule.build(Target.all(), [1, 8], list(MovieChoice), blocks=2, seed=5)
    measured = [run for run in runs if run.measured]
    assert len(measured) == 2 * 2 * 2 * 2
    for first, second in zip(measured[::2], measured[1::2], strict=True):
        assert first.seed == second.seed
        assert (first.clients, first.choice) == (second.clients, second.choice)
        assert first.target != second.target
    assert len({run.seed for run in measured}) == len(measured) // 2


# --- StateSchedule ----------------------------------------------------------


def test_every_state_gets_a_warmup_per_target_before_its_runs() -> None:
    runs = StateSchedule.build(Target.all(), [(), (1,)], [1, 4], blocks=2, seed=2)
    assert len(runs) == 2 * 2 * (2 + 2 * 2)
    assert [run.measured for run in runs[:6]] == [False, False, True, True, True, True]


def test_the_same_clients_in_a_block_share_a_seed_across_states() -> None:
    runs = StateSchedule.build(Target.all(), [(), (1,), (1, 2)], [1, 4], blocks=2, seed=2)
    seeds: dict[tuple[int, int], set[int]] = {}
    for run in runs:
        if run.measured:
            seeds.setdefault((run.block, run.clients), set()).add(run.seed)
    assert all(len(value) == 1 for value in seeds.values())


# --- BatchSchedule ----------------------------------------------------------


def test_every_combination_appears_once_per_round() -> None:
    runs = BatchSchedule.build([100, 200], [1, 4], rounds=3, seed=1)
    for round_index in range(3):
        in_round = {(size, workers) for r, size, workers in runs if r == round_index}
        assert in_round == {(100, 1), (100, 4), (200, 1), (200, 4)}
