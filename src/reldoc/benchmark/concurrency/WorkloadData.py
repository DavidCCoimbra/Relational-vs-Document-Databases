from __future__ import annotations

from dataclasses import dataclass
from itertools import accumulate
from typing import TYPE_CHECKING, ClassVar

from reldoc.benchmark.concurrency.enums.MovieChoice import MovieChoice

if TYPE_CHECKING:
    import random
    from collections.abc import Callable

    from reldoc.workload.model.Ids import MovieId, PersonId, UserId


@dataclass(frozen=True, slots=True)
class WorkloadData:
    HOT_MOVIES: ClassVar[int] = 100

    movies: tuple[MovieId, ...]
    popular_movies: tuple[MovieId, ...]
    users: tuple[UserId, ...]
    people: tuple[PersonId, ...]

    def movie_picker(self, choice: MovieChoice, rng: random.Random) -> Callable[[], MovieId]:
        if choice is MovieChoice.UNIFORM:
            return lambda: rng.choice(self.movies)
        hot = self.popular_movies[: self.HOT_MOVIES]
        weights = list(accumulate(1 / (rank + 1) for rank in range(len(hot))))
        return lambda: rng.choices(hot, cum_weights=weights)[0]
