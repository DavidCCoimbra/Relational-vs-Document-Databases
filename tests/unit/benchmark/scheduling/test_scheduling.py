from __future__ import annotations

import pytest

from reldoc.benchmark.concurrency.enums.MovieChoice import MovieChoice
from reldoc.benchmark.scheduling.BalancedOrder import BalancedOrder
from reldoc.benchmark.scheduling.ConcurrencySchedule import ConcurrencySchedule
from reldoc.benchmark.scheduling.StateSchedule import StateSchedule
from reldoc.framework.core.config.enums.Target import Target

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
