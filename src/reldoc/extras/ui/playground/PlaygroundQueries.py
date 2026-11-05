from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from reldoc.workload.model.GeoPoint import GeoPoint
from reldoc.workload.model.Ids import MovieId, PersonId, UserId
from reldoc.workload.model.queries.enums.MovieSort import MovieSort
from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
from reldoc.workload.model.queries.NearbyGenresQuery import NearbyGenresQuery
from reldoc.workload.model.queries.NearbyPairsQuery import NearbyPairsQuery

if TYPE_CHECKING:
    from collections.abc import Callable

    from reldoc.extras.ui.playground.dtos.PlaygroundInputsDto import PlaygroundInputsDto
    from reldoc.workload.contracts.IMovieReader import IMovieReader

type Call = Callable[[IMovieReader, PlaygroundInputsDto], object]


class PlaygroundQueries:
    TITLES: ClassVar[dict[str, str]] = {
        "R1": "R1 · movies of a genre in a year, newest first",
        "R2": "R2 · movies of a genre, best average first",
        "R3": "R3 · top movies of a genre with enough ratings",
        "R4": "R4 · ratings per year, all of them",
        "R5": "R5 · a user's totals and favourite genres",
        "R6": "R6 · a movie's page: genres, main cast, directors",
        "R7": "R7 · a user's latest ratings",
        "R8": "R8 · a person's filmography",
        "R9": "R9 · genres rated near a point (spatial, 3 joins)",
        "R10": "R10 · director and lead actor pairs near a point (spatial, 7 joins)",
    }
    INPUTS: ClassVar[dict[str, tuple[str, ...]]] = {
        "R1": ("genre", "year", "language", "limit"),
        "R2": ("genre", "limit"),
        "R3": ("genre", "min_ratings", "limit"),
        "R4": (),
        "R5": ("user_id", "top_genres"),
        "R6": ("movie_id",),
        "R7": ("user_id", "limit"),
        "R8": ("person_id",),
        "R9": ("longitude", "latitude", "radius_km", "nearby_min_ratings"),
        "R10": ("longitude", "latitude", "radius_km", "nearby_min_ratings", "limit"),
    }

    @classmethod
    def call(cls, operation: str) -> Call:
        calls: dict[str, Call] = {
            "R1": lambda s, i: s.search_movies(
                MovieSearchQuery(
                    genre=i.genre, year=i.year, language=i.language or None, limit=i.limit
                )
            ),
            "R2": lambda s, i: s.search_movies(
                MovieSearchQuery(genre=i.genre, sort=MovieSort.AVERAGE_RATING, limit=i.limit)
            ),
            "R3": lambda s, i: s.top_movies_by_genre(
                i.genre, min_ratings=i.min_ratings, limit=i.limit
            ),
            "R4": lambda s, _: s.ratings_per_year(),
            "R5": lambda s, i: s.user_stats(UserId(i.user_id), top_genres=i.top_genres),
            "R6": lambda s, i: s.movie_page(MovieId(i.movie_id)),
            "R7": lambda s, i: s.user_history(UserId(i.user_id), limit=i.limit),
            "R8": lambda s, i: s.filmography(PersonId(i.person_id)),
            "R9": lambda s, i: s.nearby_genres(
                NearbyGenresQuery(
                    GeoPoint(i.longitude, i.latitude), i.radius_km, min_ratings=i.nearby_min_ratings
                )
            ),
            "R10": lambda s, i: s.nearby_pairs(
                NearbyPairsQuery(
                    GeoPoint(i.longitude, i.latitude),
                    i.radius_km,
                    min_ratings=i.nearby_min_ratings,
                    limit=i.limit,
                )
            ),
        }
        return calls[operation]
