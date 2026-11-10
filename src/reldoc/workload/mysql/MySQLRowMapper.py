from __future__ import annotations

import json
from datetime import UTC
from typing import TYPE_CHECKING, Any

from reldoc.workload.model.Ids import MovieId, PersonId, UserId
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
    from decimal import Decimal

type Row = Any


class MySQLRowMapper:
    @staticmethod
    def summary(row: Row) -> MovieSummaryDto:
        return MovieSummaryDto(
            MovieId(row.movie_id),
            row.title,
            row.release_date,
            row.original_language,
            row.rating_count,
            RatingAverage.of(float(row.rating_sum), row.rating_count),
        )

    @classmethod
    def nearby_genre(cls, row: Row) -> NearbyGenreDto:
        return NearbyGenreDto(row.genre, row.total, cls._mean(row.rating_sum, row.total), row.users)

    @classmethod
    def nearby_pair(cls, row: Row) -> NearbyPairDto:
        return NearbyPairDto(
            row.director_id,
            row.director,
            row.actor_id,
            row.actor,
            row.genre,
            row.total,
            cls._mean(row.rating_sum, row.total),
            row.users,
        )

    @classmethod
    def year_activity(cls, row: Row) -> YearActivityDto:
        return YearActivityDto(row.year, row.total, cls._mean(row.rating_sum, row.total))

    @staticmethod
    def user_stats(user_id: UserId, totals: Row, genres: list[Row]) -> UserStatsDto:
        return UserStatsDto(
            user_id,
            totals.rating_count,
            RatingAverage.of(float(totals.rating_sum), totals.rating_count),
            tuple(row[0] for row in genres),
        )

    @classmethod
    def movie_page(
        cls,
        movie_id: MovieId,
        movie: Row,
        genres: list[Row],
        main_cast: list[Row],
        directors: list[Row],
    ) -> MoviePageDto:
        return cls._page(
            movie_id,
            movie,
            tuple(row[0] for row in genres),
            tuple(
                CastMemberDto(PersonId(person_id), name, character, order)
                for person_id, name, character, order in main_cast
            ),
            tuple(PersonDto(PersonId(person_id), name) for person_id, name in directors),
        )

    @classmethod
    def movie_page_from_json(cls, movie_id: MovieId, row: Row) -> MoviePageDto:
        """JSON arrays have no guaranteed order, so they are sorted here, as the SQL does."""
        cast_rows = sorted(
            json.loads(row.main_cast or "[]"),
            key=lambda c: (c["order"], c["id"], c["character"] is not None, c["character"] or ""),
        )
        genres = sorted(json.loads(row.genres or "[]"), key=lambda g: g["id"])
        directors = sorted(json.loads(row.directors or "[]"), key=lambda d: d["id"])
        return cls._page(
            movie_id,
            row,
            tuple(genre["name"] for genre in genres),
            tuple(
                CastMemberDto(PersonId(c["id"]), c["name"], c["character"], c["order"])
                for c in cast_rows
            ),
            tuple(PersonDto(PersonId(d["id"]), d["name"]) for d in directors),
        )

    @staticmethod
    def rated_movie(row: Row) -> RatedMovieDto:
        return RatedMovieDto(
            MovieId(row.movie_id), row.title, float(row.rating), row.rated_at.replace(tzinfo=UTC)
        )

    @staticmethod
    def filmography_entry(row: Row) -> FilmographyEntryDto:
        return FilmographyEntryDto(
            MovieId(row.movie_id),
            row.title,
            row.label,
            RatingAverage.of(float(row.rating_sum), row.rating_count),
        )

    @staticmethod
    def _page(
        movie_id: MovieId,
        movie: Row,
        genres: tuple[str, ...],
        main_cast: tuple[CastMemberDto, ...],
        directors: tuple[PersonDto, ...],
    ) -> MoviePageDto:
        return MoviePageDto(
            movie_id,
            movie.title,
            movie.overview,
            movie.release_date,
            movie.poster_path,
            genres,
            main_cast,
            directors,
            movie.rating_count,
            RatingAverage.of(float(movie.rating_sum), movie.rating_count),
        )

    @staticmethod
    def _mean(rating_sum: Decimal | float, total: int) -> float:
        return float(rating_sum) / total
