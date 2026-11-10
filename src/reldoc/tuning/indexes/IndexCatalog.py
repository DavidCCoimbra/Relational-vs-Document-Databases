from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection
from reldoc.credits.mongo.CreditsCollection import CreditsCollection
from reldoc.ratings.mongo.RatingsCollection import RatingsCollection
from reldoc.tuning.indexes.dtos.IndexGroupDto import IndexGroupDto
from reldoc.tuning.indexes.dtos.MongoIndexDto import MongoIndexDto
from reldoc.tuning.indexes.dtos.MySQLIndexDto import MySQLIndexDto
from reldoc.tuning.indexes.enums.IndexGroupId import IndexGroupId

if TYPE_CHECKING:
    from collections.abc import Collection


class IndexCatalog:
    PREFIX: ClassVar[str] = "reldoc_"
    """Marks the indexes tuning owns, so it never touches those from the schema."""

    GROUPS: ClassVar[tuple[IndexGroupDto, ...]] = (
        IndexGroupDto(
            IndexGroupId.FOREIGN_KEY_PARITY,
            "parity with foreign keys (R8)",
            (),
            (
                MongoIndexDto(
                    f"{PREFIX}credits_person", CreditsCollection.NAME, (("person_id", 1),)
                ),
                MongoIndexDto(f"{PREFIX}credits_movie", CreditsCollection.NAME, (("movie_id", 1),)),
            ),
        ),
        IndexGroupDto(
            IndexGroupId.GENRE_AND_YEAR,
            "genre and year (R1, R2, R3)",
            (MySQLIndexDto(f"{PREFIX}movies_release", "movies", "release_date DESC, movie_id"),),
            (
                MongoIndexDto(
                    f"{PREFIX}movies_genre_release",
                    MoviesCollection.NAME,
                    (("genres.name", 1), ("release_date", -1), ("_id", 1)),
                ),
            ),
        ),
        IndexGroupDto(
            IndexGroupId.USER_HISTORY,
            "user history (R7)",
            (
                MySQLIndexDto(
                    f"{PREFIX}ratings_history", "ratings", "user_id, rated_at DESC, movie_id"
                ),
            ),
            (
                MongoIndexDto(
                    f"{PREFIX}ratings_history",
                    RatingsCollection.NAME,
                    (("_id.user_id", 1), ("rated_at", -1), ("_id.movie_id", 1)),
                ),
            ),
        ),
        IndexGroupDto(
            IndexGroupId.RATINGS_PER_YEAR,
            "ratings per year, test only (R4)",
            (MySQLIndexDto(f"{PREFIX}ratings_year", "ratings", "rated_at, rating"),),
            (
                MongoIndexDto(
                    f"{PREFIX}ratings_year",
                    RatingsCollection.NAME,
                    (("rated_at", 1), ("rating", 1)),
                ),
            ),
        ),
        IndexGroupDto(
            IndexGroupId.NEARBY_RATINGS,
            "ratings near a point (R9, R10)",
            (MySQLIndexDto(f"{PREFIX}users_location", "users", "location", kind="SPATIAL INDEX"),),
            (
                MongoIndexDto(
                    f"{PREFIX}ratings_location", RatingsCollection.NAME, (("location", "2dsphere"),)
                ),
            ),
        ),
        IndexGroupDto(
            IndexGroupId.MOVIE_PAGE,
            "movie page, MySQL only: Mongo keeps the cast in the movie (R6)",
            (
                MySQLIndexDto(
                    f"{PREFIX}cast_movie_order", "cast_credits", "movie_id, cast_order, person_id"
                ),
                MySQLIndexDto(f"{PREFIX}crew_movie_job", "crew_credits", "movie_id, job"),
            ),
            (),
        ),
    )

    KEPT: ClassVar[tuple[IndexGroupId, ...]] = (
        IndexGroupId.FOREIGN_KEY_PARITY,
        IndexGroupId.GENRE_AND_YEAR,
        IndexGroupId.NEARBY_RATINGS,
    )
    """The groups that earned their place in the final design."""

    @classmethod
    def selected(cls, numbers: Collection[int]) -> tuple[IndexGroupDto, ...]:
        unknown = set(numbers) - {group.number for group in cls.GROUPS}
        if unknown:
            msg = f"unknown index groups: {sorted(unknown)}"
            raise ValueError(msg)
        return tuple(group for group in cls.GROUPS if group.number in numbers)
