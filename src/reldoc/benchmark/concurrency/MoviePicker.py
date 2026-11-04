from __future__ import annotations

from itertools import accumulate
from typing import TYPE_CHECKING, ClassVar

from reldoc.benchmark.concurrency.enums.MovieChoice import MovieChoice

if TYPE_CHECKING:
    import random
    from collections.abc import Callable

    from reldoc.benchmark.concurrency.dtos.WorkloadDataDto import WorkloadDataDto
    from reldoc.workload.model.Ids import MovieId


class MoviePicker:
    HOT_MOVIES: ClassVar[int] = 100

    @classmethod
    def of(
        cls, data: WorkloadDataDto, choice: MovieChoice, rng: random.Random
    ) -> Callable[[], MovieId]:
        if choice is MovieChoice.UNIFORM:
            return lambda: rng.choice(data.movies)
        hot = data.popular_movies[: cls.HOT_MOVIES]
        weights = list(accumulate(1 / (rank + 1) for rank in range(len(hot))))
        return lambda: rng.choices(hot, cum_weights=weights)[0]
