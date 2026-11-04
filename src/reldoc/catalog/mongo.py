"""`movies` collection in MongoDB (ADR 0016) and its conversion from Parquet."""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from bson import Int64

from bda.etl.batches import TablePlan
from bda.etl.steps import records

if TYPE_CHECKING:
    from bda.etl.contracts import TableSet

_REQUIRED_MAX_CAST = 10

MOVIES_SCHEMA: dict[str, Any] = {
    "bsonType": "object",
    "additionalProperties": False,
    # Required: what the application itself keeps. Metadata from the source (TMDB), such as the
    # original title, `adult` and the TMDB votes, is optional: a movie created in the app has none.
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
        "main_cast": {"bsonType": "array", "maxItems": _REQUIRED_MAX_CAST},
        "directors": {"bsonType": "array"},
    },
}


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


def movies_plan(tables: TableSet) -> TablePlan:
    return TablePlan("movies", [_document(row) for row in records(tables["movies"])])
