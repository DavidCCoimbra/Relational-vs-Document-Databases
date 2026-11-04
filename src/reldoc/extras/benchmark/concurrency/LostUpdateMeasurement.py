from __future__ import annotations

from threading import Barrier, Thread
from typing import TYPE_CHECKING, override

from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.extras.benchmark.concurrency.dtos.LostUpdateResultDto import LostUpdateResultDto

if TYPE_CHECKING:
    from collections.abc import Callable

    from reldoc.framework.core.config.enums.Target import Target
    from reldoc.workload.contracts.IProbedStore import IProbedStore
    from reldoc.workload.model.Ids import MovieId


class LostUpdateMeasurement(IMeasurement[LostUpdateResultDto]):
    def __init__(
        self,
        store: IProbedStore,
        movie_id: MovieId,
        *,
        target: Target,
        clients: int,
        increments: int,
    ) -> None:
        self._store = store
        self._movie_id = movie_id
        self._target = target
        self._clients = clients
        self._increments = increments

    @override
    def run(self) -> LostUpdateResultDto:
        store, movie = self._store, self._movie_id
        original = store.movie_rating_count(movie)
        expected = self._clients * self._increments
        try:
            unsafe_final = self._race(
                lambda: store.set_rating_count_unsafely(movie, store.movie_rating_count(movie) + 1)
            )
            atomic_final = self._race(lambda: store.increment_rating_count(movie))
        finally:
            store.set_rating_count_unsafely(movie, original)
        return LostUpdateResultDto(
            self._target,
            self._clients,
            self._increments,
            expected,
            expected - unsafe_final,
            expected - atomic_final,
        )

    def _race(self, operation: Callable[[], None]) -> int:
        self._store.set_rating_count_unsafely(self._movie_id, 0)
        barrier = Barrier(self._clients)

        def client() -> None:
            barrier.wait()
            for _ in range(self._increments):
                operation()

        threads = [Thread(target=client) for _ in range(self._clients)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return self._store.movie_rating_count(self._movie_id)
