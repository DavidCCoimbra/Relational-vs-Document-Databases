from __future__ import annotations

from typing import TYPE_CHECKING, cast

from reldoc.workload.model.Ids import MovieId
from reldoc.workload.model.RatingAverage import RatingAverage
from reldoc.workload.model.results.CastMemberDto import CastMemberDto
from reldoc.workload.model.results.FilmographyEntryDto import FilmographyEntryDto
from reldoc.workload.model.results.MoviePageDto import MoviePageDto
from reldoc.workload.model.results.MovieSummaryDto import MovieSummaryDto
from reldoc.workload.model.results.NearbyGenreDto import NearbyGenreDto
from reldoc.workload.model.results.NearbyPairDto import NearbyPairDto
from reldoc.workload.model.results.PersonDto import PersonDto
from reldoc.workload.model.results.RatedMovieDto import RatedMovieDto
from reldoc.workload.model.results.UserStatsDto import UserStatsDto
from reldoc.workload.model.results.YearActivityDto import YearActivityDto

if TYPE_CHECKING:
    from datetime import date, datetime

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument
    from reldoc.workload.model.Ids import UserId
    from reldoc.workload.mongo.documents.MovieDocument import MovieDocument


class MongoDocumentMapper:
    @classmethod
    def summary(cls, document: MongoDocument) -> MovieSummaryDto:
        movie = cast("MovieDocument", document)
        return MovieSummaryDto(
            movie["_id"],
            movie["title"],
            cls._day(movie.get("release_date")),
            movie.get("original_language"),
            movie["rating_count"],
            RatingAverage.of(movie["rating_sum"], movie["rating_count"]),
        )

    @classmethod
    def nearby_genre(cls, row: MongoDocument) -> NearbyGenreDto:
        return NearbyGenreDto(
            row["_id"], row["total"], cls._mean(row["rating_sum"], row["total"]), row["users"]
        )

    @classmethod
    def nearby_pair(cls, row: MongoDocument) -> NearbyPairDto:
        key = row["_id"]
        return NearbyPairDto(
            key["director_id"],
            key["director"],
            key["actor_id"],
            key["actor"],
            key["genre"],
            row["total"],
            cls._mean(row["rating_sum"], row["total"]),
            row["users"],
        )

    @staticmethod
    def year_activity(row: MongoDocument) -> YearActivityDto:
        return YearActivityDto(row["_id"], row["total"], row["rating_sum"] / row["total"])

    @staticmethod
    def user_stats(
        user_id: UserId, user: MongoDocument, genres: list[MongoDocument]
    ) -> UserStatsDto:
        return UserStatsDto(
            user_id,
            user["rating_count"],
            RatingAverage.of(user["rating_sum"], user["rating_count"]),
            tuple(row["_id"] for row in genres),
        )

    @classmethod
    def movie_page(cls, movie_id: MovieId, document: MongoDocument) -> MoviePageDto:
        movie = cast("MovieDocument", document)
        return MoviePageDto(
            movie_id,
            movie["title"],
            movie.get("overview"),
            cls._day(movie.get("release_date")),
            movie.get("poster_path"),
            tuple(item["name"] for item in sorted(movie["genres"], key=lambda g: g["id"])),
            tuple(
                CastMemberDto(p["person_id"], p["name"], p["character"], p["order"])
                for p in movie["main_cast"]
            ),
            tuple(PersonDto(p["person_id"], p["name"]) for p in movie["directors"]),
            movie["rating_count"],
            RatingAverage.of(movie["rating_sum"], movie["rating_count"]),
        )

    @staticmethod
    def rated_movie(row: MongoDocument) -> RatedMovieDto:
        return RatedMovieDto(
            MovieId(row["_id"]["movie_id"]), row["movie"]["title"], row["rating"], row["rated_at"]
        )

    @staticmethod
    def filmography_entry(row: MongoDocument) -> FilmographyEntryDto:
        return FilmographyEntryDto(
            MovieId(row["movie_id"]),
            row["movie"]["title"],
            row["label"],
            RatingAverage.of(row["movie"]["rating_sum"], row["movie"]["rating_count"]),
        )

    @staticmethod
    def _day(value: datetime | None) -> date | None:
        return value.date() if value else None

    @staticmethod
    def _mean(rating_sum: float, total: int) -> float:
        return float(rating_sum) / total
