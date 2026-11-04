from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING, Any, ClassVar

from bson import Int64

from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
from reldoc.framework.etl.steps.DriverRows import DriverRows

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet


class MoviesCollection:
    NAME: ClassVar[str] = "movies"
    MAX_CAST: ClassVar[int] = 10

    SCHEMA: ClassVar[dict[str, Any]] = {
        "bsonType": "object",
        "additionalProperties": False,
        "required": [
            "_id",
            "title",
            "rating_count",
            "rating_sum",
            "genres",
            "companies",
            "keywords",
            "main_cast",
            "directors",
        ],
        "properties": {
            "_id": {"bsonType": "int"},
            "movielens_id": {"bsonType": "int"},
            "imdb_id": {"bsonType": "string"},
            "title": {"bsonType": "string"},
            "original_title": {"bsonType": "string"},
            "original_language": {"bsonType": "string"},
            "release_date": {"bsonType": "date"},
            "status": {"bsonType": "string"},
            "runtime": {"bsonType": "int", "minimum": 1},
            "budget": {"bsonType": "long", "minimum": 1},
            "revenue": {"bsonType": "long", "minimum": 1},
            "overview": {"bsonType": "string"},
            "tagline": {"bsonType": "string"},
            "homepage": {"bsonType": "string"},
            "poster_path": {"bsonType": "string"},
            "adult": {"bsonType": "bool"},
            "tmdb_vote_average": {"bsonType": "double"},
            "tmdb_vote_count": {"bsonType": "int"},
            "tmdb_popularity": {"bsonType": "double"},
            "rating_count": {"bsonType": "int", "minimum": 0},
            "rating_sum": {"bsonType": "double", "minimum": 0},
            "collection": {"bsonType": "object", "required": ["id", "name"]},
            "genres": {"bsonType": "array"},
            "companies": {"bsonType": "array"},
            "keywords": {"bsonType": "array"},
            "main_cast": {"bsonType": "array", "maxItems": MAX_CAST},
            "directors": {"bsonType": "array"},
        },
    }

    @classmethod
    def plan(cls, tables: TableSet) -> TablePlanDto:
        return TablePlanDto(
            cls.NAME, [cls._document(row) for row in DriverRows.of(tables["movies"])]
        )

    @staticmethod
    def _document(row: dict[str, Any]) -> dict[str, Any]:
        doc = {key: value for key, value in row.items() if value is not None}
        doc["_id"] = doc.pop("movie_id")

        for key in ("budget", "revenue"):
            if key in doc:
                doc[key] = Int64(doc[key])

        released = doc.get("release_date")

        if isinstance(released, date):
            doc["release_date"] = datetime(released.year, released.month, released.day)  # noqa: DTZ001 - BSON stores UTC

        doc["rating_sum"] = float(doc["rating_sum"])

        return doc
