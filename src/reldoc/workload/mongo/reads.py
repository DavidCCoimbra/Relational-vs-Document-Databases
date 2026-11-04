"""R1 to R8 in MongoDB: run the query, map the documents (ADRs 0014, 0016 and 0019)."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from bda.core.errors import NotFoundError
from bda.workload.model import MovieSort
from bda.workload.mongo import mappers, pipelines
from bda.workload.store import MovieStore

if TYPE_CHECKING:
    from pymongo import MongoClient
    from pymongo.database import Database

    from bda.infrastructure.mongo import MongoDocument
    from bda.workload.improvements import StoreImprovements
    from bda.workload.model import (
        FilmographyEntry,
        MovieId,
        MoviePage,
        MovieSearch,
        MovieSummary,
        PersonId,
        RatedMovie,
        UserId,
        UserStats,
        YearActivity,
    )
    from bda.workload.mongo.pipelines import Filter, SortKeys


class MongoReads(MovieStore):
    _client: MongoClient[MongoDocument]
    _database: Database[MongoDocument]
    _improvements: StoreImprovements

    def _find_movies(self, match: Filter, sort: SortKeys, limit: int) -> list[MovieSummary]:
        cursor = (
            self._database["movies"].find(match, pipelines.SUMMARY_FIELDS).sort(sort).limit(limit)
        )
        return [mappers.to_summary(row) for row in cursor]

    def _ranked_by_average(self, match: Filter, limit: int) -> list[MovieSummary]:
        if self._improvements.stored_average:
            return self._find_movies(match, pipelines.BY_STORED_AVERAGE, limit)
        rows = self._database["movies"].aggregate(
            pipelines.ranked_by_computed_average(match, limit=limit)
        )
        return [mappers.to_summary(row) for row in rows]

    @override
    def search_movies(self, search: MovieSearch) -> list[MovieSummary]:
        match = pipelines.movie_search_filter(search)
        if search.sort is MovieSort.AVERAGE_RATING:
            return self._ranked_by_average(match, search.limit)
        return self._find_movies(match, pipelines.BY_RELEASE_DATE, search.limit)

    @override
    def top_movies_by_genre(
        self, genre: str, *, min_ratings: int, limit: int
    ) -> list[MovieSummary]:
        match = pipelines.top_movies_filter(genre, min_ratings=min_ratings)
        return self._ranked_by_average(match, limit)

    @override
    def ratings_per_year(self) -> list[YearActivity]:
        rows = self._database["ratings"].aggregate(pipelines.ratings_per_year())
        return [mappers.to_year_activity(row) for row in rows]

    @override
    def user_stats(self, user_id: UserId, *, top_genres: int) -> UserStats:
        user = self._database["users"].find_one({"_id": user_id})
        if user is None:
            msg = f"user {user_id}"
            raise NotFoundError(msg)
        genres = self._database["ratings"].aggregate(
            pipelines.favorite_genres(user_id, top=top_genres)
        )
        return mappers.to_user_stats(user_id, user, list(genres))

    @override
    def movie_page(self, movie_id: MovieId) -> MoviePage:
        movie = self._database["movies"].find_one({"_id": movie_id})
        if movie is None:
            msg = f"movie {movie_id}"
            raise NotFoundError(msg)
        return mappers.to_movie_page(movie_id, movie)

    @override
    def user_history(self, user_id: UserId, *, limit: int) -> list[RatedMovie]:
        rows = self._database["ratings"].aggregate(pipelines.user_history(user_id, limit=limit))
        return [mappers.to_rated_movie(row) for row in rows]

    @override
    def filmography(self, person_id: PersonId) -> list[FilmographyEntry]:
        rows = self._database["credits"].aggregate(pipelines.filmography(person_id))
        return [mappers.to_filmography_entry(row) for row in rows]
