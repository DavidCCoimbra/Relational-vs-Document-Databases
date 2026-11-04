from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from reldoc.workload.model.queries.enums.MovieSort import MovieSort
from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery

if TYPE_CHECKING:
    from collections.abc import Callable

    from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
    from reldoc.workload.contracts.IMovieReader import IMovieReader


class PlannedOperations:
    """R1 to R8 with fixed arguments, so every plan describes the same calls."""

    GENRE: ClassVar[str] = "Drama"
    YEAR: ClassVar[int] = 1995
    MIN_RATINGS: ClassVar[int] = 20
    LIMIT: ClassVar[int] = 20
    TOP_GENRES: ClassVar[int] = 5

    @classmethod
    def of(cls, store: IMovieReader, inputs: PlanInputsDto) -> dict[str, Callable[[], object]]:
        return {
            "R1": lambda: store.search_movies(
                MovieSearchQuery(genre=cls.GENRE, year=cls.YEAR, limit=cls.LIMIT)
            ),
            "R2": lambda: store.search_movies(
                MovieSearchQuery(genre=cls.GENRE, sort=MovieSort.AVERAGE_RATING, limit=cls.LIMIT)
            ),
            "R3": lambda: store.top_movies_by_genre(
                cls.GENRE, min_ratings=cls.MIN_RATINGS, limit=cls.LIMIT
            ),
            "R4": store.ratings_per_year,
            "R5": lambda: store.user_stats(inputs.user_id, top_genres=cls.TOP_GENRES),
            "R6": lambda: store.movie_page(inputs.movie_id),
            "R7": lambda: store.user_history(inputs.user_id, limit=cls.LIMIT),
            "R8": lambda: store.filmography(inputs.person_id),
        }
