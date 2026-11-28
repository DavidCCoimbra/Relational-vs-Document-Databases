from __future__ import annotations

import random
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, ClassVar

from reldoc.benchmark.timing.dtos.TimedStepDto import TimedStepDto
from reldoc.tuning.plans.PlannedOperations import PlannedOperations
from reldoc.workload.model.commands.AddMovieCommand import AddMovieCommand
from reldoc.workload.model.commands.dtos.CastCreditDto import CastCreditDto
from reldoc.workload.model.commands.dtos.GenreDto import GenreDto
from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import GenreId, MovieId
from reldoc.workload.model.Rating import Rating

if TYPE_CHECKING:
    from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
    from reldoc.workload.contracts.IProbedStore import IProbedStore
    from reldoc.workload.model.Ids import PersonId, UserId


class TimedSteps:
    FIRST_RATING: ClassVar[Rating] = Rating(4.0)
    NEW_RATING: ClassVar[Rating] = Rating(2.5)
    RESERVED_LOCATION: ClassVar[GeoPoint] = GeoPoint(0.0, 0.0)
    RESERVED_MOVIE_OFFSET: ClassVar[int] = 100_000
    NEW_MOVIE_GENRES: ClassVar[tuple[GenreDto, ...]] = (
        GenreDto(GenreId(16), "Animation"),
        GenreDto(GenreId(18), "Drama"),
    )

    @classmethod
    def of(
        cls,
        store: IProbedStore,
        inputs: PlanInputsDto,
        user: UserId,
        *,
        seed: int | None = None,
        cast: tuple[PersonId, ...] = (),
    ) -> list[TimedStepDto]:
        movie = inputs.movie_id
        new_movie = cls.new_movie(user, cast)
        reads = [
            TimedStepDto(operation, call)
            for operation, call in PlannedOperations.of(store, inputs).items()
        ]
        if seed is not None:
            random.Random(seed).shuffle(reads)  # noqa: S311 - a repeatable order, not security
        return [
            *reads,
            TimedStepDto(
                "W1",
                lambda: store.rate_movie(cls._rating(user, inputs)),
                setup=lambda: store.add_user(user, cls.RESERVED_LOCATION),
            ),
            TimedStepDto("W2", lambda: store.update_rating(user, movie, cls.NEW_RATING)),
            TimedStepDto("W3", lambda: store.delete_rating(user, movie)),
            TimedStepDto(
                "W4",
                lambda: store.delete_user(user),
                setup=lambda: store.rate_movie(cls._rating(user, inputs)),
            ),
            TimedStepDto(
                "W5",
                lambda: store.add_movie(new_movie),
                teardown=lambda: store.delete_movie(new_movie.movie_id),
            ),
        ]

    @classmethod
    def new_movie(cls, user: UserId, cast: tuple[PersonId, ...]) -> AddMovieCommand:
        movie_id = MovieId(user + cls.RESERVED_MOVIE_OFFSET)
        roles = tuple(
            CastCreditDto(f"time-{movie_id:010d}-{order:02d}", person, "Someone", order)
            for order, person in enumerate(cast)
        )
        return AddMovieCommand(
            movie_id, "Timed Movie", "en", date(2026, 11, 1), cls.NEW_MOVIE_GENRES, roles
        )

    @classmethod
    def _rating(cls, user: UserId, inputs: PlanInputsDto) -> RateMovieCommand:
        return RateMovieCommand(user, inputs.movie_id, cls.FIRST_RATING, datetime.now(UTC))
