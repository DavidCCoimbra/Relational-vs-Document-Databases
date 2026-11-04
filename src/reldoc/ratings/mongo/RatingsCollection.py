from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
from reldoc.framework.etl.steps.DriverRows import DriverRows
from reldoc.ratings.mongo.GeoJsonPoint import GeoJsonPoint

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet


class RatingsCollection:
    NAME: ClassVar[str] = "ratings"

    SCHEMA: ClassVar[dict[str, Any]] = {
        "bsonType": "object",
        "additionalProperties": False,
        "required": ["_id", "rating", "rated_at", "location"],
        "properties": {
            "_id": {
                "bsonType": "object",
                "additionalProperties": False,
                "required": ["user_id", "movie_id"],
                "properties": {"user_id": {"bsonType": "int"}, "movie_id": {"bsonType": "int"}},
            },
            "rating": {"bsonType": "double", "minimum": 0.5, "maximum": 5, "multipleOf": 0.5},
            "rated_at": {"bsonType": "date"},
            "location": GeoJsonPoint.SCHEMA,
        },
    }

    @classmethod
    def plan(cls, tables: TableSet) -> TablePlanDto:
        users = tables["users"]
        located = dict(
            zip(
                users["user_id"].tolist(),
                zip(users["longitude"], users["latitude"], strict=True),
                strict=True,
            )
        )
        return TablePlanDto(
            cls.NAME,
            [
                {
                    "_id": {"user_id": row["user_id"], "movie_id": row["movie_id"]},
                    "rating": float(row["rating"]),
                    "rated_at": row["rated_at"],
                    "location": GeoJsonPoint.of(*located[row["user_id"]]),
                }
                for row in DriverRows.of(tables["ratings"])
            ],
        )
