"""From MongoDB documents to the workload's types. Separate from fetching them.

The IDs of a typed document already have their types; the others are wrapped here.
"""

from __future__ import annotations

from datetime import date, datetime  # noqa: TC003 - used at runtime by the annotations' values
from typing import TYPE_CHECKING, cast

from bda.workload.model import (
    CastMember,
    FilmographyEntry,
    MovieId,
    MoviePage,
    MovieSummary,
    Person,
    RatedMovie,
    UserId,
    UserStats,
    YearActivity,
    average,
)

if TYPE_CHECKING:
    from bda.infrastructure.mongo import MongoDocument
    from bda.workload.mongo.documents import MovieDocument


def _day(value: datetime | None) -> date | None:
    return value.date() if value else None


def to_summary(document: MongoDocument) -> MovieSummary:
    movie = cast("MovieDocument", document)
    return MovieSummary(
        movie["_id"],
        movie["title"],
        _day(movie.get("release_date")),
        movie.get("original_language"),
        movie["rating_count"],
        average(movie["rating_sum"], movie["rating_count"]),
    )


def to_year_activity(row: MongoDocument) -> YearActivity:
    return YearActivity(row["_id"], row["total"], row["rating_sum"] / row["total"])


def to_user_stats(user_id: UserId, user: MongoDocument, genres: list[MongoDocument]) -> UserStats:
    return UserStats(
        user_id,
        user["rating_count"],
        average(user["rating_sum"], user["rating_count"]),
        tuple(row["_id"] for row in genres),
    )


def to_movie_page(movie_id: MovieId, document: MongoDocument) -> MoviePage:
    movie = cast("MovieDocument", document)
    return MoviePage(
        movie_id,
        movie["title"],
        movie.get("overview"),
        _day(movie.get("release_date")),
        movie.get("poster_path"),
        tuple(item["name"] for item in sorted(movie["genres"], key=lambda g: g["id"])),
        tuple(
            CastMember(p["person_id"], p["name"], p["character"], p["order"])
            for p in movie["main_cast"]
        ),
        tuple(Person(p["person_id"], p["name"]) for p in movie["directors"]),
        movie["rating_count"],
        average(movie["rating_sum"], movie["rating_count"]),
    )


def to_rated_movie(row: MongoDocument) -> RatedMovie:
    return RatedMovie(
        MovieId(row["_id"]["movie_id"]), row["movie"]["title"], row["rating"], row["rated_at"]
    )


def to_filmography_entry(row: MongoDocument) -> FilmographyEntry:
    return FilmographyEntry(
        MovieId(row["movie_id"]),
        row["movie"]["title"],
        row["label"],
        average(row["movie"]["rating_sum"], row["movie"]["rating_count"]),
    )
