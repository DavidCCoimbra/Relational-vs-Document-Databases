from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection
from reldoc.credits.mongo.CreditsCollection import CreditsCollection
from reldoc.ratings.mongo.RatingsCollection import RatingsCollection
from reldoc.ratings.mongo.UsersCollection import UsersCollection
from reldoc.workload.contracts.IMovieReader import IMovieReader
from reldoc.workload.errors.NotFoundError import NotFoundError
from reldoc.workload.model.queries.enums.MovieSort import MovieSort
from reldoc.workload.mongo.MongoDocumentMapper import MongoDocumentMapper
from reldoc.workload.mongo.MongoPipelines import MongoPipelines

if TYPE_CHECKING:
    from pymongo.database import Database

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument
    from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto
    from reldoc.workload.model.Ids import MovieId, PersonId, UserId
    from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
    from reldoc.workload.model.queries.NearbyGenresQuery import NearbyGenresQuery
    from reldoc.workload.model.queries.NearbyPairsQuery import NearbyPairsQuery
    from reldoc.workload.model.results.FilmographyEntryDto import FilmographyEntryDto
    from reldoc.workload.model.results.MoviePageDto import MoviePageDto
    from reldoc.workload.model.results.MovieSummaryDto import MovieSummaryDto
    from reldoc.workload.model.results.NearbyGenreDto import NearbyGenreDto
    from reldoc.workload.model.results.NearbyPairDto import NearbyPairDto
    from reldoc.workload.model.results.RatedMovieDto import RatedMovieDto
    from reldoc.workload.model.results.UserStatsDto import UserStatsDto
    from reldoc.workload.model.results.YearActivityDto import YearActivityDto
    from reldoc.workload.mongo.MongoPipelines import Filter, SortKeys


class MongoMovieReader(IMovieReader):
    def __init__(
        self, database: Database[MongoDocument], improvements: StoreImprovementsDto
    ) -> None:
        self._movies = database[MoviesCollection.NAME]
        self._users = database[UsersCollection.NAME]
        self._ratings = database[RatingsCollection.NAME]
        self._credits = database[CreditsCollection.NAME]
        self._improvements = improvements

    @override
    def search_movies(self, search: MovieSearchQuery) -> list[MovieSummaryDto]:
        movie_filter = MongoPipelines.movie_search(search)
        if search.sort is MovieSort.AVERAGE_RATING:
            return self._ranked_by_average(movie_filter, search.limit)
        return self._find_movies(movie_filter, MongoPipelines.BY_RELEASE_DATE, search.limit)

    @override
    def top_movies_by_genre(
        self, genre: str, *, min_ratings: int, limit: int
    ) -> list[MovieSummaryDto]:
        return self._ranked_by_average(
            MongoPipelines.top_movies(genre, min_ratings=min_ratings), limit
        )

    @override
    def ratings_per_year(self) -> list[YearActivityDto]:
        rows = self._ratings.aggregate(MongoPipelines.ratings_per_year())
        return [MongoDocumentMapper.year_activity(row) for row in rows]

    @override
    def user_stats(self, user_id: UserId, *, top_genres: int) -> UserStatsDto:
        user = self._users.find_one({"_id": user_id})
        if user is None:
            raise NotFoundError.user(user_id)
        genres = self._ratings.aggregate(MongoPipelines.favorite_genres(user_id, top=top_genres))
        return MongoDocumentMapper.user_stats(user_id, user, list(genres))

    @override
    def movie_page(self, movie_id: MovieId) -> MoviePageDto:
        movie = self._movies.find_one({"_id": movie_id})
        if movie is None:
            raise NotFoundError.movie(movie_id)
        return MongoDocumentMapper.movie_page(movie_id, movie)

    @override
    def user_history(self, user_id: UserId, *, limit: int) -> list[RatedMovieDto]:
        rows = self._ratings.aggregate(MongoPipelines.user_history(user_id, limit=limit))
        return [MongoDocumentMapper.rated_movie(row) for row in rows]

    @override
    def filmography(self, person_id: PersonId) -> list[FilmographyEntryDto]:
        rows = self._credits.aggregate(MongoPipelines.filmography(person_id))
        return [MongoDocumentMapper.filmography_entry(row) for row in rows]

    @override
    def nearby_genres(self, query: NearbyGenresQuery) -> list[NearbyGenreDto]:
        rows = self._ratings.aggregate(MongoPipelines.nearby_genres(query))
        return [MongoDocumentMapper.nearby_genre(row) for row in rows]

    @override
    def nearby_pairs(self, query: NearbyPairsQuery) -> list[NearbyPairDto]:
        rows = self._ratings.aggregate(MongoPipelines.nearby_pairs(query))
        return [MongoDocumentMapper.nearby_pair(row) for row in rows]

    def _find_movies(
        self, movie_filter: Filter, sort: SortKeys, limit: int
    ) -> list[MovieSummaryDto]:
        cursor = (
            self._movies.find(movie_filter, MongoPipelines.SUMMARY_FIELDS).sort(sort).limit(limit)
        )
        return [MongoDocumentMapper.summary(row) for row in cursor]

    def _ranked_by_average(self, movie_filter: Filter, limit: int) -> list[MovieSummaryDto]:
        if self._improvements.stored_average:
            return self._find_movies(movie_filter, MongoPipelines.BY_STORED_AVERAGE, limit)
        rows = self._movies.aggregate(
            MongoPipelines.ranked_by_computed_average(movie_filter, limit=limit)
        )
        return [MongoDocumentMapper.summary(row) for row in rows]
