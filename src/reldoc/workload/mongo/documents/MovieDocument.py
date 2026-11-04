from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from datetime import datetime

    from reldoc.workload.model.Ids import MovieId
    from reldoc.workload.mongo.documents.EmbeddedCast import EmbeddedCast
    from reldoc.workload.mongo.documents.EmbeddedPerson import EmbeddedPerson
    from reldoc.workload.mongo.documents.NamedItem import NamedItem


class MovieDocument(TypedDict, total=False):
    _id: MovieId
    title: str
    overview: str
    release_date: datetime
    original_language: str
    poster_path: str
    rating_count: int
    rating_sum: float
    genres: list[NamedItem]
    main_cast: list[EmbeddedCast]
    directors: list[EmbeddedPerson]
