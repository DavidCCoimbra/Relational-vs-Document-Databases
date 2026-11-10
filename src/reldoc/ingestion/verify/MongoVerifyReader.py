from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection
from reldoc.credits.CreditRules import CreditRules
from reldoc.credits.enums.CreditType import CreditType
from reldoc.credits.mongo.CreditsCollection import CreditsCollection
from reldoc.credits.mongo.PeopleCollection import PeopleCollection
from reldoc.ingestion.verify.contracts.IVerifyReader import IVerifyReader
from reldoc.ratings.mongo.RatingsCollection import RatingsCollection
from reldoc.ratings.mongo.UsersCollection import UsersCollection

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pymongo.collection import Collection
    from pymongo.database import Database

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument
    from reldoc.ingestion.verify.contracts.IVerifyReader import (
        CreditFields,
        Locations,
        MovieFields,
        RatingValues,
        Totals,
    )


class MongoVerifyReader(IVerifyReader):
    def __init__(self, database: Database[MongoDocument]) -> None:
        self._database = database

    @override
    def counts(self) -> dict[str, int]:
        collections = (
            MoviesCollection,
            UsersCollection,
            RatingsCollection,
            PeopleCollection,
            CreditsCollection,
        )
        return {c.NAME: self._database[c.NAME].count_documents({}) for c in collections}

    @override
    def totals(self) -> dict[str, Totals]:
        return {
            self.BY_MOVIE: self._grouped("movie_id"),
            self.BY_USER: self._grouped("user_id"),
            self.STORED_MOVIES: self._stored(self._database[MoviesCollection.NAME]),
            self.STORED_USERS: self._stored(self._database[UsersCollection.NAME]),
        }

    @override
    def movies(self, sample: Sequence[int]) -> dict[int, MovieFields]:
        return {movie: self._movie(movie) for movie in sample}

    @override
    def locations(self) -> Locations:
        users = self._database[UsersCollection.NAME].find({}, {"location": 1})
        return {user["_id"]: tuple(user["location"]["coordinates"]) for user in users}

    @override
    def ratings(self, sample: Sequence[int]) -> RatingValues:
        found = self._database[RatingsCollection.NAME].find(
            {"_id.movie_id": {"$in": list(sample)}}, {"rating": 1, "rated_at": 1}
        )
        return {
            (doc["_id"]["user_id"], doc["_id"]["movie_id"]): (
                float(doc["rating"]),
                doc["rated_at"].replace(tzinfo=None).isoformat(timespec="seconds"),
            )
            for doc in found
        }

    @override
    def credits(self, sample: Sequence[int]) -> CreditFields:
        found = self._database[CreditsCollection.NAME].find({"movie_id": {"$in": list(sample)}})
        return {
            doc["_id"]: (
                doc["movie_id"],
                doc["person_id"],
                doc["type"],
                doc.get("character"),
                doc.get("order"),
                doc.get("department"),
                doc.get("job"),
            )
            for doc in found
        }

    def stale_locations(self) -> int:
        pipeline: list[dict[str, Any]] = [
            {
                "$lookup": {
                    "from": UsersCollection.NAME,
                    "localField": "_id.user_id",
                    "foreignField": "_id",
                    "as": "user",
                    "pipeline": [{"$project": {"location": 1}}],
                }
            },
            {"$match": {"$expr": {"$ne": ["$location", {"$first": "$user.location"}]}}},
            {"$count": "stale"},
        ]
        rows = list(self._database[RatingsCollection.NAME].aggregate(pipeline))
        return int(rows[0]["stale"]) if rows else 0

    def broken_embeddings(self, sample: Sequence[int]) -> list[int]:
        """Movies whose embedded cast is not the first of their credits, in the order the movie
        page shows them, or whose directors are not all of them."""
        return [movie for movie in sample if not self._embedding_matches(movie)]

    def _movie(self, movie: int) -> MovieFields:
        doc = self._database[MoviesCollection.NAME].find_one({"_id": movie})
        if doc is None:
            return {}

        released = doc.get("release_date")

        return {
            "movie_id": doc["_id"],
            "title": doc["title"],
            "original_title": doc.get("original_title"),
            "original_language": doc.get("original_language"),
            "release_date": released.date().isoformat() if released else None,
            "status": doc.get("status"),
            "runtime": doc.get("runtime"),
            "budget": doc.get("budget"),
            "revenue": doc.get("revenue"),
            "adult": doc.get("adult"),
            "tmdb_vote_count": doc.get("tmdb_vote_count"),
            "rating_count": doc["rating_count"],
            "rating_sum": doc["rating_sum"],
            "collection_id": doc["collection"]["id"] if "collection" in doc else None,
            "genres": sorted(item["id"] for item in doc["genres"]),
            "companies": sorted(item["id"] for item in doc["companies"]),
            "keywords": sorted(item["id"] for item in doc["keywords"]),
            "cast_people": sorted(self._credited(movie, {"type": CreditType.CAST.value})),
            "directors": sorted(item["person_id"] for item in doc["directors"]),
        }

    def _embedding_matches(self, movie: int) -> bool:
        doc = self._database[MoviesCollection.NAME].find_one(
            {"_id": movie}, {"main_cast": 1, "directors": 1}
        )

        if doc is None:
            return False

        cast_credits = self._database[CreditsCollection.NAME].find(
            {"movie_id": movie, "type": CreditType.CAST.value},
            {"person_id": 1, "character": 1, "order": 1},
        )
        cast = sorted((c["order"], c["person_id"], c["character"]) for c in cast_credits)
        directors = self._credited(movie, {"job": CreditRules.DIRECTOR_JOB})
        embedded_cast = [(p["order"], p["person_id"], p["character"]) for p in doc["main_cast"]]
        embedded_directors = {person["person_id"] for person in doc["directors"]}

        return (
            embedded_cast == cast[: CreditRules.MAIN_CAST_SIZE] and embedded_directors == directors
        )

    def _credited(self, movie: int, condition: MongoDocument) -> set[int]:
        found = self._database[CreditsCollection.NAME].find(
            {"movie_id": movie, **condition}, {"person_id": 1}
        )

        return {credit["person_id"] for credit in found}

    def _grouped(self, field: str) -> Totals:
        pipeline: list[MongoDocument] = [
            {"$group": {"_id": f"$_id.{field}", "count": {"$sum": 1}, "sum": {"$sum": "$rating"}}}
        ]

        ratings = self._database[RatingsCollection.NAME]

        return {
            doc["_id"]: (doc["count"], float(doc["sum"])) for doc in ratings.aggregate(pipeline)
        }

    @staticmethod
    def _stored(collection: Collection[MongoDocument]) -> Totals:
        fields = {"rating_count": 1, "rating_sum": 1}

        return {
            doc["_id"]: (doc["rating_count"], float(doc["rating_sum"]))
            for doc in collection.find({}, fields)
        }
