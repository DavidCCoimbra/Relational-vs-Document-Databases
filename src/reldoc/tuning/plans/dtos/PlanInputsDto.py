from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.workload.model.GeoPoint import GeoPoint
    from reldoc.workload.model.Ids import MovieId, PersonId, UserId


@dataclass(frozen=True, slots=True)
class PlanInputsDto:
    user_id: UserId
    movie_id: MovieId
    person_id: PersonId
    center: GeoPoint
