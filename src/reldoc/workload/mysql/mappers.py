"""From MySQL rows to the workload's types. Separate from fetching them.

The IDs are wrapped here, where they come in as plain integers from the driver.
"""

from __future__ import annotations

import json
from datetime import UTC
from typing import Any

from bda.workload.model import (
    CastMember,
    FilmographyEntry,
    MovieId,
    MoviePage,
    MovieSummary,
    Person,
    PersonId,
    RatedMovie,
    UserId,
    UserStats,
    YearActivity,
    average,
)

type Row = Any
"""A row from the driver, whose columns depend on the query."""


def to_summary(row: Row) -> MovieSummary:
    return MovieSummary(
        MovieId(row.movie_id),
        row.title,
        row.release_date,
        row.original_language,
        row.rating_count,
        average(float(row.rating_sum), row.rating_count),
    )


def to_year_activity(row: Row) -> YearActivity:
    return YearActivity(row.year, row.total, float(row.rating_sum) / row.total)


def to_user_stats(user_id: UserId, totals: Row, genres: list[Row]) -> UserStats:
    return UserStats(
        user_id,
        totals.rating_count,
        average(float(totals.rating_sum), totals.rating_count),
        tuple(row[0] for row in genres),
    )


def _page(
    movie_id: MovieId,
    movie: Row,
    genres: tuple[str, ...],
    main_cast: tuple[CastMember, ...],
    directors: tuple[Person, ...],
) -> MoviePage:
    return MoviePage(
        movie_id,
        movie.title,
        movie.overview,
        movie.release_date,
        movie.poster_path,
        genres,
        main_cast,
        directors,
        movie.rating_count,
        average(float(movie.rating_sum), movie.rating_count),
    )


def to_movie_page(
    movie_id: MovieId, movie: Row, genres: list[Row], main_cast: list[Row], directors: list[Row]
) -> MoviePage:
    return _page(
        movie_id,
        movie,
        tuple(row[0] for row in genres),
        tuple(
            CastMember(PersonId(person_id), name, character, order)
            for person_id, name, character, order in main_cast
        ),
        tuple(Person(PersonId(person_id), name) for person_id, name in directors),
    )


def to_movie_page_from_json(movie_id: MovieId, row: Row) -> MoviePage:
    """JSON arrays have no guaranteed order, so they are sorted here, as the SQL did before."""
    cast_rows = sorted(
        json.loads(row.main_cast or "[]"),
        key=lambda c: (c["order"], c["id"], c["character"] is not None, c["character"] or ""),
    )
    genres = sorted(json.loads(row.genres or "[]"), key=lambda g: g["id"])
    directors = sorted(json.loads(row.directors or "[]"), key=lambda d: d["id"])
    return _page(
        movie_id,
        row,
        tuple(genre["name"] for genre in genres),
        tuple(
            CastMember(PersonId(c["id"]), c["name"], c["character"], c["order"]) for c in cast_rows
        ),
        tuple(Person(PersonId(director["id"]), director["name"]) for director in directors),
    )


def to_rated_movie(row: Row) -> RatedMovie:
    return RatedMovie(
        MovieId(row.movie_id), row.title, float(row.rating), row.rated_at.replace(tzinfo=UTC)
    )


def to_filmography_entry(row: Row) -> FilmographyEntry:
    return FilmographyEntry(
        MovieId(row.movie_id),
        row.title,
        row.label,
        average(float(row.rating_sum), row.rating_count),
    )
