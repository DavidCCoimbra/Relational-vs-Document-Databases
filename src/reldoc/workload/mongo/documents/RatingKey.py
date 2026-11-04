from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from reldoc.workload.model.Ids import MovieId, UserId


class RatingKey(TypedDict):
    user_id: UserId
    movie_id: MovieId
