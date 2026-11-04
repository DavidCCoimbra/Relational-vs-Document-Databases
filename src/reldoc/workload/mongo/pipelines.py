"""Every filter and pipeline MongoDB runs, named after the workload (ADR 0019). Only queries."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from pymongo import DESCENDING

from bda.workload.mongo.documents import user_ratings_filter

if TYPE_CHECKING:
    from bda.workload.model import MovieSearch, PersonId, UserId

type Filter = dict[str, Any]
type Pipeline = list[dict[str, Any]]
type SortKeys = list[tuple[str, int]]

SUMMARY_FIELDS = {
    "title": 1,
    "release_date": 1,
    "original_language": 1,
    "rating_count": 1,
    "rating_sum": 1,
}
BY_RELEASE_DATE: SortKeys = [("release_date", DESCENDING), ("_id", 1)]
BY_STORED_AVERAGE: SortKeys = [("average_rating", DESCENDING), ("_id", 1)]

_COMPUTED_AVERAGE = {
    "$cond": [
        {"$gt": ["$rating_count", 0]},
        {"$divide": ["$rating_sum", "$rating_count"]},
        None,
    ]
}


def movie_search_filter(search: MovieSearch) -> Filter:
    """R1 and R2."""
    match: Filter = {}
    if search.genre is not None:
        match["genres.name"] = search.genre
    if search.year is not None:
        match["release_date"] = {
            "$gte": datetime(search.year, 1, 1, tzinfo=UTC),
            "$lt": datetime(search.year + 1, 1, 1, tzinfo=UTC),
        }
    if search.language is not None:
        match["original_language"] = search.language
    return match


def top_movies_filter(genre: str, *, min_ratings: int) -> Filter:
    """R3."""
    return {"genres.name": genre, "rating_count": {"$gte": min_ratings}}


def ranked_by_computed_average(match: Filter, *, limit: int) -> Pipeline:
    """R2 and R3, without a stored average."""
    return [
        {"$match": match},
        {"$project": SUMMARY_FIELDS | {"average": _COMPUTED_AVERAGE}},
        {"$sort": {"average": DESCENDING, "_id": 1}},
        {"$limit": limit},
    ]


def ratings_per_year() -> Pipeline:
    """R4."""
    return [
        {
            "$group": {
                "_id": {"$year": "$rated_at"},
                "total": {"$sum": 1},
                "rating_sum": {"$sum": "$rating"},
            }
        },
        {"$sort": {"_id": 1}},
    ]


def favorite_genres(user_id: UserId, *, top: int) -> Pipeline:
    """R5."""
    return [
        {"$match": user_ratings_filter(user_id)},
        {
            "$lookup": {
                "from": "movies",
                "localField": "_id.movie_id",
                "foreignField": "_id",
                "as": "movie",
                "pipeline": [{"$project": {"genres": 1}}],
            }
        },
        {"$unwind": "$movie"},
        {"$unwind": "$movie.genres"},
        {"$group": {"_id": "$movie.genres.name", "total": {"$sum": 1}}},
        {"$sort": {"total": DESCENDING, "_id": 1}},
        {"$limit": top},
    ]


def user_history(user_id: UserId, *, limit: int) -> Pipeline:
    """R7. `_id.user_id` repeats the range, but only it can use the history index (ADR 0020)."""
    return [
        {"$match": {**user_ratings_filter(user_id), "_id.user_id": user_id}},
        {"$sort": {"rated_at": DESCENDING, "_id.movie_id": 1}},
        {"$limit": limit},
        {
            "$lookup": {
                "from": "movies",
                "localField": "_id.movie_id",
                "foreignField": "_id",
                "as": "movie",
                "pipeline": [{"$project": {"title": 1}}],
            }
        },
        {"$unwind": "$movie"},
    ]


def filmography(person_id: PersonId) -> Pipeline:
    """R8."""
    return [
        {"$match": {"person_id": person_id}},
        {"$set": {"label": {"$ifNull": ["$character", "$job"]}}},
        {
            "$lookup": {
                "from": "movies",
                "localField": "movie_id",
                "foreignField": "_id",
                "as": "movie",
                "pipeline": [{"$project": {"title": 1, "rating_count": 1, "rating_sum": 1}}],
            }
        },
        {"$unwind": "$movie"},
        {"$sort": {"movie_id": 1, "label": 1}},
    ]
