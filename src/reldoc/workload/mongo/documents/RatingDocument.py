from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from datetime import datetime

    from reldoc.workload.mongo.documents.RatingKey import RatingKey


class RatingDocument(TypedDict):
    _id: RatingKey
    rating: float
    rated_at: datetime
