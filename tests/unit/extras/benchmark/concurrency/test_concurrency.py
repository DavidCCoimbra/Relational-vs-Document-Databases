from __future__ import annotations

from unittest.mock import MagicMock

from reldoc.extras.benchmark.concurrency.LostUpdateMeasurement import LostUpdateMeasurement
from reldoc.framework.core.config.enums.Target import Target
from reldoc.workload.contracts.IProbedStore import IProbedStore
from reldoc.workload.model.Ids import MovieId

# --- LostUpdateMeasurement -----------------------------------------------------


def test_the_atomic_increment_loses_nothing_and_the_count_is_restored() -> None:
    counts = {MovieId(1): 42}
    store = MagicMock(spec=IProbedStore)
    store.movie_rating_count.side_effect = lambda movie: counts[movie]
    store.set_rating_count_unsafely.side_effect = counts.__setitem__
    store.increment_rating_count.side_effect = lambda movie: counts.__setitem__(
        movie, counts[movie] + 1
    )
    outcome = LostUpdateMeasurement(
        store, MovieId(1), target=Target.MYSQL, clients=4, increments=50
    ).run()
    assert outcome.expected == 200
    assert outcome.atomic_lost == 0
    assert counts[MovieId(1)] == 42
