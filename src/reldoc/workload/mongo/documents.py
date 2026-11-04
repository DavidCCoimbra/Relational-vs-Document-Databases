"""The shape of the documents the workload reads and writes (ADRs 0016 and 0019)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, TypedDict

from bson import MaxKey, MinKey

if TYPE_CHECKING:
    from collections.abc import Mapping

    from bda.infrastructure.mongo import MongoDocument
    from bda.workload.model import MovieId, NewMovie, NewRating, PersonId, UserId

MAIN_CAST_SIZE = 10


class NamedItem(TypedDict):
    id: int
    name: str


class EmbeddedCast(TypedDict):
    person_id: PersonId
    name: str
    character: str
    order: int


class EmbeddedPerson(TypedDict):
    person_id: PersonId
    name: str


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


class RatingKey(TypedDict):
    user_id: UserId
    movie_id: MovieId


class RatingDocument(TypedDict):
    _id: RatingKey
    rating: float
    rated_at: datetime


def user_ratings_filter(user_id: UserId) -> dict[str, Any]:
    """A range over the composite `_id`, the only form that uses its index (ADR 0016)."""
    return {
        "_id": {
            "$gte": {"user_id": user_id, "movie_id": MinKey()},
            "$lte": {"user_id": user_id, "movie_id": MaxKey()},
        }
    }


def new_rating_document(rating: NewRating) -> MongoDocument:
    return {
        "_id": {"user_id": rating.user_id, "movie_id": rating.movie_id},
        "rating": rating.score.value,
        "rated_at": rating.stored_at,
    }


def new_movie_document(
    movie: NewMovie, person_names: Mapping[PersonId, str], *, stored_average: bool
) -> MongoDocument:
    """W4. The main cast is embedded with the names, so reading a movie takes one document."""
    released = movie.release_date
    main_cast = sorted(movie.cast, key=lambda c: (c.order, c.person_id, c.character))
    return {
        "_id": movie.movie_id,
        "title": movie.title,
        "original_language": movie.original_language,
        "release_date": datetime(released.year, released.month, released.day, tzinfo=UTC),
        "rating_count": 0,
        "rating_sum": 0.0,
        **({"average_rating": None} if stored_average else {}),
        "genres": [{"id": genre.genre_id, "name": genre.name} for genre in movie.genres],
        "companies": [],
        "keywords": [],
        "main_cast": [
            {
                "person_id": credit.person_id,
                "name": person_names[credit.person_id],
                "character": credit.character,
                "order": credit.order,
            }
            for credit in main_cast[:MAIN_CAST_SIZE]
        ],
        "directors": [],
    }


def new_cast_credit_documents(movie: NewMovie) -> list[MongoDocument]:
    return [
        {
            "_id": credit.credit_id,
            "movie_id": movie.movie_id,
            "person_id": credit.person_id,
            "type": "cast",
            "character": credit.character,
            "order": credit.order,
        }
        for credit in movie.cast
    ]
