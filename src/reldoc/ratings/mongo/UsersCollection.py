from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
from reldoc.framework.etl.steps.DriverRows import DriverRows
from reldoc.ratings.mongo.GeoJsonPoint import GeoJsonPoint

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet


class UsersCollection:
    NAME: ClassVar[str] = "users"

    SCHEMA: ClassVar[dict[str, Any]] = {
        "bsonType": "object",
        "additionalProperties": False,
        "required": ["_id", "rating_count", "rating_sum", "location"],
        "properties": {
            "_id": {"bsonType": "int"},
            "rating_count": {"bsonType": "int", "minimum": 0},
            "rating_sum": {"bsonType": "double", "minimum": 0},
            "location": GeoJsonPoint.SCHEMA,
        },
    }

    @classmethod
    def plan(cls, tables: TableSet) -> TablePlanDto:
        return TablePlanDto(
            cls.NAME,
            [
                {
                    "_id": row["user_id"],
                    "rating_count": row["rating_count"],
                    "rating_sum": float(row["rating_sum"]),
                    "location": GeoJsonPoint.of(row["longitude"], row["latitude"]),
                }
                for row in DriverRows.of(tables["users"])
            ],
        )
