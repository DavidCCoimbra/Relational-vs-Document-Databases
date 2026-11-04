from __future__ import annotations

import random
from datetime import UTC, datetime
from typing import TYPE_CHECKING, ClassVar

from reldoc.benchmark.timing.dtos.TimedStepDto import TimedStepDto
from reldoc.tuning.plans.PlannedOperations import PlannedOperations
from reldoc.workload.model.commands.RateMovieCommand import RateMovieCommand
from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Rating import Rating

if TYPE_CHECKING:
    from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
    from reldoc.workload.contracts.IMovieStore import IMovieStore
    from reldoc.workload.model.Ids import UserId


class TimedSteps:
    FIRST_RATING: ClassVar[Rating] = Rating(4.0)
    NEW_RATING: ClassVar[Rating] = Rating(2.5)
    RESERVED_LOCATION: ClassVar[GeoPoint] = GeoPoint(0.0, 0.0)

    @classmethod
    def of(
        cls, store: IMovieStore, inputs: PlanInputsDto, user: UserId, *, seed: int | None = None
    ) -> list[TimedStepDto]:
        movie = inputs.movie_id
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
        ]

    @classmethod
    def _rating(cls, user: UserId, inputs: PlanInputsDto) -> RateMovieCommand:
        return RateMovieCommand(user, inputs.movie_id, cls.FIRST_RATING, datetime.now(UTC))
