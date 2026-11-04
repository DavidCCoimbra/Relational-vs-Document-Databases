from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime

    from reldoc.workload.model.Ids import MovieId, UserId
    from reldoc.workload.model.Rating import Rating


@dataclass(frozen=True, slots=True)
class RateMovieCommand:
    user_id: UserId
    movie_id: MovieId
    score: Rating
    rated_at: datetime

    @property
    def stored_at(self) -> datetime:
        """In UTC with whole seconds: the precision of the MySQL column."""
        return self.rated_at.astimezone(UTC).replace(microsecond=0)
