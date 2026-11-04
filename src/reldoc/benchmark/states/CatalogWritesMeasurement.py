from __future__ import annotations

import random
import time
from datetime import date
from typing import TYPE_CHECKING, ClassVar, override

from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.benchmark.measurement.dtos.SampleDto import SampleDto
from reldoc.benchmark.measurement.LatencyStats import LatencyStats
from reldoc.credits.CreditRules import CreditRules
from reldoc.workload.model.commands.AddMovieCommand import AddMovieCommand
from reldoc.workload.model.commands.dtos.CastCreditDto import CastCreditDto
from reldoc.workload.model.commands.dtos.GenreDto import GenreDto
from reldoc.workload.model.Ids import GenreId, MovieId

if TYPE_CHECKING:
    from reldoc.benchmark.concurrency.dtos.WorkloadDataDto import WorkloadDataDto
    from reldoc.benchmark.measurement.dtos.OperationSummaryDto import OperationSummaryDto
    from reldoc.workload.contracts.IProbedStore import IProbedStore
    from reldoc.workload.model.Ids import PersonId


class CatalogWritesMeasurement(IMeasurement[tuple["OperationSummaryDto", ...]]):
    RESERVED_MOVIE_BASE: ClassVar[int] = 9_200_000
    GENRES: ClassVar[tuple[GenreDto, ...]] = (
        GenreDto(GenreId(16), "Animation"),
        GenreDto(GenreId(18), "Drama"),
    )

    def __init__(
        self, store: IProbedStore, data: WorkloadDataDto, *, count: int, seed: int
    ) -> None:
        self._store = store
        self._data = data
        self._count = count
        self._seed = seed

    @override
    def run(self) -> tuple[OperationSummaryDto, ...]:
        rng = random.Random(self._seed)  # noqa: S311 - repeatable workload, not security
        cast_size = CreditRules.MAIN_CAST_SIZE
        movies = [
            self._movie(
                MovieId(self.RESERVED_MOVIE_BASE + i), rng.sample(self._data.people, cast_size)
            )
            for i in range(self._count)
        ]
        samples: list[SampleDto] = []
        created: list[MovieId] = []
        try:
            for movie in movies:
                start = time.perf_counter_ns()
                self._store.add_movie(movie)
                samples.append(SampleDto("add_movie", time.perf_counter_ns() - start))
                created.append(movie.movie_id)
        finally:
            for movie_id in created:
                start = time.perf_counter_ns()
                self._store.delete_movie(movie_id)
                samples.append(SampleDto("delete_movie", time.perf_counter_ns() - start))
        return LatencyStats.by_kind(samples)

    @classmethod
    def _movie(cls, movie_id: MovieId, people: list[PersonId]) -> AddMovieCommand:
        cast = tuple(
            CastCreditDto(f"bench-{movie_id:010d}-{order:02d}", person, "Someone", order)
            for order, person in enumerate(people)
        )
        return AddMovieCommand(
            movie_id, "Benchmark Movie", "en", date(2026, 11, 1), cls.GENRES, cast
        )
