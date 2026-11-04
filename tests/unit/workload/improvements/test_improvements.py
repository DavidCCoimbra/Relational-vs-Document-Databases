from __future__ import annotations

from reldoc.workload.improvements.enums.Improvement import Improvement
from reldoc.workload.improvements.StoreImprovements import StoreImprovements


def test_every_improvement_is_off_by_default() -> None:
    assert StoreImprovements() == StoreImprovements(
        single_query_movie_page=False, stored_average=False
    )


def test_improvements_are_chosen_by_number() -> None:
    chosen = StoreImprovements.from_numbers([Improvement.STORED_AVERAGE.value])

    assert chosen == StoreImprovements(stored_average=True)


def test_all_turns_every_improvement_on() -> None:
    assert StoreImprovements.all() == StoreImprovements(
        single_query_movie_page=True, stored_average=True
    )
    assert Improvement.all() == (Improvement.SINGLE_QUERY_MOVIE_PAGE, Improvement.STORED_AVERAGE)
