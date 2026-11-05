from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, ClassVar

from bson import MaxKey, MinKey
from pymongo import DESCENDING

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection
from reldoc.workload.improvements.StoredAverageSchema import StoredAverageSchema

if TYPE_CHECKING:
    from reldoc.workload.model.Ids import PersonId, UserId
    from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
    from reldoc.workload.model.queries.NearbyGenresQuery import NearbyGenresQuery
    from reldoc.workload.model.queries.NearbyPairsQuery import NearbyPairsQuery

type Filter = dict[str, Any]
type Pipeline = list[dict[str, Any]]
type SortKeys = list[tuple[str, int]]


class MongoPipelines:
    SUMMARY_FIELDS: ClassVar[dict[str, int]] = {
        "title": 1,
        "release_date": 1,
        "original_language": 1,
        "rating_count": 1,
        "rating_sum": 1,
    }
    BY_RELEASE_DATE: ClassVar[SortKeys] = [("release_date", DESCENDING), ("_id", 1)]
    BY_STORED_AVERAGE: ClassVar[SortKeys] = [(StoredAverageSchema.FIELD, DESCENDING), ("_id", 1)]
    COMPUTED_AVERAGE: ClassVar[dict[str, Any]] = {
        "$cond": [
            {"$gt": ["$rating_count", 0]},
            {"$divide": ["$rating_sum", "$rating_count"]},
            None,
        ]
    }

    @staticmethod
    def user_ratings(user_id: UserId) -> Filter:
        """A range over the composite `_id`: the only form that uses its index."""
        return {
            "_id": {
                "$gte": {"user_id": user_id, "movie_id": MinKey()},
                "$lte": {"user_id": user_id, "movie_id": MaxKey()},
            }
        }

    @staticmethod
    def movie_search(search: MovieSearchQuery) -> Filter:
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

    @staticmethod
    def top_movies(genre: str, *, min_ratings: int) -> Filter:
        return {"genres.name": genre, "rating_count": {"$gte": min_ratings}}

    @classmethod
    def ranked_by_computed_average(cls, match: Filter, *, limit: int) -> Pipeline:
        return [
            {"$match": match},
            {"$project": cls.SUMMARY_FIELDS | {"average": cls.COMPUTED_AVERAGE}},
            {"$sort": {"average": DESCENDING, "_id": 1}},
            {"$limit": limit},
        ]

    @staticmethod
    def nearby_genres(query: NearbyGenresQuery) -> Pipeline:
        center = [query.center.longitude, query.center.latitude]
        return [
            {
                "$match": {
                    "location": {"$geoWithin": {"$centerSphere": [center, query.radius_radians]}}
                }
            },
            {
                "$lookup": {
                    "from": MoviesCollection.NAME,
                    "localField": "_id.movie_id",
                    "foreignField": "_id",
                    "as": "movie",
                    "pipeline": [{"$project": {"genres.name": 1}}],
                }
            },
            {"$unwind": "$movie"},
            {"$unwind": "$movie.genres"},
            {
                "$group": {
                    "_id": "$movie.genres.name",
                    "total": {"$sum": 1},
                    "rating_sum": {"$sum": "$rating"},
                    "users": {"$addToSet": "$_id.user_id"},
                }
            },
            {"$match": {"total": {"$gte": query.min_ratings}}},
            {
                "$project": {
                    "total": 1,
                    "rating_sum": 1,
                    "users": {"$size": "$users"},
                    "average": {"$divide": ["$rating_sum", "$total"]},
                }
            },
            {"$sort": {"average": DESCENDING, "_id": 1}},
        ]

    @staticmethod
    def ratings_per_year() -> Pipeline:
        return [
            {"$sort": {"rated_at": 1}},
            {"$project": {"_id": 0, "rated_at": 1, "rating": 1}},
            {
                "$group": {
                    "_id": {"$year": "$rated_at"},
                    "total": {"$sum": 1},
                    "rating_sum": {"$sum": "$rating"},
                }
            },
            {"$sort": {"_id": 1}},
        ]

    @staticmethod
    def nearby_pairs(query: NearbyPairsQuery) -> Pipeline:
        """One join, to the movies: their genres, directors and lead actor are inside each."""
        center = [query.center.longitude, query.center.latitude]
        movie = "$movie"
        return [
            {
                "$match": {
                    "location": {"$geoWithin": {"$centerSphere": [center, query.radius_radians]}}
                }
            },
            {
                "$lookup": {
                    "from": MoviesCollection.NAME,
                    "localField": "_id.movie_id",
                    "foreignField": "_id",
                    "as": "movie",
                    "pipeline": [{"$project": {"genres.name": 1, "directors": 1, "main_cast": 1}}],
                }
            },
            {"$unwind": movie},
            {"$unwind": f"{movie}.main_cast"},
            {"$match": {"movie.main_cast.order": 0}},
            {"$unwind": f"{movie}.directors"},
            {"$unwind": f"{movie}.genres"},
            {
                "$group": {
                    "_id": {
                        "director_id": "$movie.directors.person_id",
                        "director": "$movie.directors.name",
                        "actor_id": "$movie.main_cast.person_id",
                        "actor": "$movie.main_cast.name",
                        "genre": "$movie.genres.name",
                    },
                    "total": {"$sum": 1},
                    "rating_sum": {"$sum": "$rating"},
                    "users": {"$addToSet": "$_id.user_id"},
                }
            },
            {"$match": {"total": {"$gte": query.min_ratings}}},
            {
                "$project": {
                    "total": 1,
                    "rating_sum": 1,
                    "users": {"$size": "$users"},
                    "average": {"$divide": ["$rating_sum", "$total"]},
                }
            },
            {
                "$sort": {
                    "average": DESCENDING,
                    "total": DESCENDING,
                    "_id.director_id": 1,
                    "_id.actor_id": 1,
                    "_id.genre": 1,
                }
            },
            {"$limit": query.limit},
        ]

    @classmethod
    def favorite_genres(cls, user_id: UserId, *, top: int) -> Pipeline:
        """The user's movies in one array, so the join is a single query over all of them."""
        return [
            {"$match": cls.user_ratings(user_id)},
            {"$group": {"_id": None, "movies": {"$push": "$_id.movie_id"}}},
            {
                "$lookup": {
                    "from": MoviesCollection.NAME,
                    "localField": "movies",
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

    @classmethod
    def user_history(cls, user_id: UserId, *, limit: int) -> Pipeline:
        """`_id.user_id` repeats the range, but only it can use the history index."""
        return [
            {"$match": {**cls.user_ratings(user_id), "_id.user_id": user_id}},
            {"$sort": {"rated_at": DESCENDING, "_id.movie_id": 1}},
            {"$limit": limit},
            {
                "$lookup": {
                    "from": MoviesCollection.NAME,
                    "localField": "_id.movie_id",
                    "foreignField": "_id",
                    "as": "movie",
                    "pipeline": [{"$project": {"title": 1}}],
                }
            },
            {"$unwind": "$movie"},
        ]

    @staticmethod
    def filmography(person_id: PersonId) -> Pipeline:
        return [
            {"$match": {"person_id": person_id}},
            {"$set": {"label": {"$ifNull": ["$character", "$job"]}}},
            {
                "$lookup": {
                    "from": MoviesCollection.NAME,
                    "localField": "movie_id",
                    "foreignField": "_id",
                    "as": "movie",
                    "pipeline": [{"$project": {"title": 1, "rating_count": 1, "rating_sum": 1}}],
                }
            },
            {"$unwind": "$movie"},
            {"$sort": {"movie_id": 1, "label": 1}},
        ]

    @staticmethod
    def movie_totals_change(count: int, delta: float, *, stored_average: bool) -> Any:  # noqa: ANN401 - update or pipeline
        """With a stored average the update needs a pipeline: it depends on the new totals."""
        if not stored_average:
            return {"$inc": {"rating_count": count, "rating_sum": delta}}
        return [
            {
                "$set": {
                    "rating_count": {"$add": ["$rating_count", count]},
                    "rating_sum": {"$add": ["$rating_sum", delta]},
                }
            },
            {"$set": {StoredAverageSchema.FIELD: MongoPipelines.COMPUTED_AVERAGE}},
        ]
