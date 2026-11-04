"""`users` and `ratings` collections in MongoDB (ADR 0016) and their conversion from Parquet."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from bda.etl.batches import TablePlan
from bda.etl.steps import records

if TYPE_CHECKING:
    from bda.etl.contracts import TableSet

USERS_SCHEMA: dict[str, Any] = {
    "bsonType": "object",
    "additionalProperties": False,
    "required": ["_id", "rating_count", "rating_sum"],
    "properties": {
        "_id": {"bsonType": "int"},
        "rating_count": {"bsonType": "int", "minimum": 0},
        "rating_sum": {"bsonType": "double", "minimum": 0},
    },
}

RATINGS_SCHEMA: dict[str, Any] = {
    "bsonType": "object",
    "additionalProperties": False,
    "required": ["_id", "rating", "rated_at"],
    "properties": {
        "_id": {
            "bsonType": "object",
            "additionalProperties": False,
            "required": ["user_id", "movie_id"],
            "properties": {"user_id": {"bsonType": "int"}, "movie_id": {"bsonType": "int"}},
        },
        "rating": {"bsonType": "double", "minimum": 0.5, "maximum": 5, "multipleOf": 0.5},
        "rated_at": {"bsonType": "date"},
    },
}


def users_plan(tables: TableSet) -> TablePlan:
    return TablePlan(
        "users",
        [
            {
                "_id": row["user_id"],
                "rating_count": row["rating_count"],
                "rating_sum": float(row["rating_sum"]),
            }
            for row in records(tables["users"])
        ],
    )


def ratings_plan(tables: TableSet) -> TablePlan:
    return TablePlan(
        "ratings",
        [
            {
                "_id": {"user_id": row["user_id"], "movie_id": row["movie_id"]},
                "rating": float(row["rating"]),
                "rated_at": row["rated_at"],
            }
            for row in records(tables["ratings"])
        ],
    )
