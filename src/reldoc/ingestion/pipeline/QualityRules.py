from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from reldoc.framework.etl.quality.NotEmptyCheck import NotEmptyCheck
from reldoc.framework.etl.quality.NotNullCheck import NotNullCheck
from reldoc.framework.etl.quality.ReferentialIntegrityCheck import ReferentialIntegrityCheck
from reldoc.framework.etl.quality.RowCountCheck import RowCountCheck
from reldoc.framework.etl.quality.UniqueKeyCheck import UniqueKeyCheck

if TYPE_CHECKING:
    from reldoc.framework.core.config.enums.DataLevel import DataLevel
    from reldoc.framework.etl.quality.abstracts.QualityCheckBase import QualityCheckBase


class QualityRules:
    RAW_TABLES: ClassVar[tuple[str, ...]] = (
        "raw_movies",
        "raw_keywords",
        "raw_credits",
        "raw_ratings",
        "raw_links",
        "raw_cities",
    )

    CLEAN_TABLES: ClassVar[tuple[str, ...]] = (
        "movies",
        "users",
        "ratings",
        "people",
        "cast_credits",
        "crew_credits",
    )

    @classmethod
    def raw_checks(cls) -> list[QualityCheckBase]:
        return [NotEmptyCheck(table) for table in cls.RAW_TABLES]

    @staticmethod
    def clean_checks(level: DataLevel) -> list[QualityCheckBase]:
        return [
            UniqueKeyCheck("movies", ["movie_id"]),
            UniqueKeyCheck("users", ["user_id"]),
            UniqueKeyCheck("ratings", ["user_id", "movie_id"]),
            UniqueKeyCheck("people", ["person_id"]),
            UniqueKeyCheck("cast_credits", ["credit_id"]),
            UniqueKeyCheck("crew_credits", ["credit_id"]),
            NotNullCheck("movies", ["movie_id", "title", "original_title", "rating_count"]),
            NotNullCheck("ratings", ["user_id", "movie_id", "rating", "rated_at"]),
            NotNullCheck("people", ["person_id", "name"]),
            NotNullCheck("users", ["longitude", "latitude"]),
            ReferentialIntegrityCheck("ratings", "user_id", "users", "user_id"),
            ReferentialIntegrityCheck("ratings", "movie_id", "movies", "movie_id"),
            ReferentialIntegrityCheck("cast_credits", "movie_id", "movies", "movie_id"),
            ReferentialIntegrityCheck("cast_credits", "person_id", "people", "person_id"),
            ReferentialIntegrityCheck("crew_credits", "movie_id", "movies", "movie_id"),
            ReferentialIntegrityCheck("crew_credits", "person_id", "people", "person_id"),
            RowCountCheck("ratings", level.rating_target),
        ]
