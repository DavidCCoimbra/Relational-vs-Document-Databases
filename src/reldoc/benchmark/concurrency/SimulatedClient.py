from __future__ import annotations

import logging
import random
import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING, ClassVar

from reldoc.benchmark.concurrency.MoviePicker import MoviePicker
from reldoc.benchmark.measurement.dtos.SampleDto import SampleDto
from reldoc.benchmark.metrics.NullRunObserver import NullRunObserver
from reldoc.framework.core.errors.ReldocError import ReldocError
from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
from reldoc.workload.model.queries.enums.MovieSort import MovieSort
from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
from reldoc.workload.model.Rating import Rating

if TYPE_CHECKING:
    from collections.abc import Callable

    from reldoc.benchmark.concurrency.dtos.WorkloadDataDto import WorkloadDataDto
    from reldoc.benchmark.concurrency.enums.MovieChoice import MovieChoice
    from reldoc.benchmark.metrics.contracts.IRunObserver import IRunObserver
    from reldoc.workload.contracts.IMovieStore import IMovieStore
    from reldoc.workload.model.Ids import MovieId, UserId

logger = logging.getLogger(__name__)

type Operation = Callable[[], object]
type Step = tuple[str, Operation, Callable[[], None]]


class SimulatedClient:
    READ_SHARE: ClassVar[float] = 0.8
    MIXED_READS: ClassVar[tuple[str, ...]] = ("R1", "R2", "R3", "R5", "R6", "R7", "R8")
    """R4 aggregates every rating: in the mix it took most of the databases' time, so it is
    measured on its own."""
    REVISIT_SHARE: ClassVar[float] = 0.5
    RATING_VALUES: ClassVar[tuple[Rating, ...]] = tuple(Rating(v / 2) for v in range(1, 11))
    GENRES: ClassVar[tuple[str, ...]] = ("Drama", "Comedy", "Action", "Thriller", "Romance")

    def __init__(  # noqa: PLR0913 - the parameters of a client, all keyword-only
        self,
        store: IMovieStore,
        data: WorkloadDataDto,
        *,
        user_id: UserId,
        choice: MovieChoice,
        seed: int,
        target: str,
        read_share: float,
        observer: IRunObserver | None = None,
    ) -> None:
        self._store = store
        self._data = data
        self._user_id = user_id
        self._target = target
        self._read_share = read_share
        self._observer = observer or NullRunObserver()
        self._rng = random.Random(seed)  # noqa: S311 - repeatable workload, not security
        self._pick_movie = MoviePicker.of(data, choice, self._rng)
        self._rated: list[MovieId] = []
        self.samples: list[SampleDto] = []
        self.errors = 0

    def run(self, finished: Callable[[], bool]) -> None:
        while not finished():
            kind, operation, on_success = self._next()
            failed = False
            unexpected: Exception | None = None
            start = time.perf_counter_ns()
            try:
                operation()
            except ReldocError:
                failed = True
            except Exception as error:  # noqa: BLE001 - logged below, once the clock stops
                unexpected = error
                failed = True
            elapsed_ns = time.perf_counter_ns() - start
            if unexpected is not None:
                logger.error("client %d failed in %s", self._user_id, kind, exc_info=unexpected)
            if failed:
                self.errors += 1
            else:
                on_success()
            # Failures count too, or the slowest operations would vanish from the percentiles.
            self.samples.append(SampleDto(kind, elapsed_ns))
            self._observer.operation(self._target, kind, elapsed_ns / 1e9, failed=failed)

    def _next(self) -> Step:
        if self._rng.random() < self._read_share:
            kind, operation = self._read()
            return kind, operation, self._nothing
        return self._write()

    def _read(self) -> tuple[str, Operation]:
        store, data, rng = self._store, self._data, self._rng
        movie, user, genre = self._pick_movie(), rng.choice(data.users), rng.choice(self.GENRES)
        year, person = rng.randint(1980, 2015), rng.choice(data.people)
        by_year = MovieSearchQuery(genre=genre, year=year)
        by_average = MovieSearchQuery(genre=genre, sort=MovieSort.AVERAGE_RATING)
        reads: dict[str, Operation] = {
            "R1": lambda: store.search_movies(by_year),
            "R2": lambda: store.search_movies(by_average),
            "R3": lambda: store.top_movies_by_genre(genre, min_ratings=20, limit=20),
            "R5": lambda: store.user_stats(user, top_genres=5),
            "R6": lambda: store.movie_page(movie),
            "R7": lambda: store.user_history(user, limit=20),
            "R8": lambda: store.filmography(person),
        }
        kind = rng.choice(self.MIXED_READS)
        return kind, reads[kind]

    def _write(self) -> Step:
        rng, store, user = self._rng, self._store, self._user_id
        if self._rated and rng.random() < self.REVISIT_SHARE:
            movie = rng.choice(self._rated)
            if rng.random() < self.REVISIT_SHARE:
                value = rng.choice(self.RATING_VALUES)
                return "W2", lambda: store.update_rating(user, movie, value), self._nothing
            return (
                "W3",
                lambda: store.delete_rating(user, movie),
                lambda: self._rated.remove(movie),
            )
        movie = self._pick_movie()
        if movie in self._rated:
            value = rng.choice(self.RATING_VALUES)
            return "W2", lambda: store.update_rating(user, movie, value), self._nothing
        command = RateMovieCommand(user, movie, rng.choice(self.RATING_VALUES), datetime.now(UTC))
        return "W1", lambda: store.rate_movie(command), lambda: self._rated.append(movie)

    @staticmethod
    def _nothing() -> None: ...
