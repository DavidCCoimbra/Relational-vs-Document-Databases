from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from reldoc.credits.enums.Gender import Gender
from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
from reldoc.framework.etl.steps.DriverRows import DriverRows

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet


class PeopleCollection:
    NAME: ClassVar[str] = "people"

    SCHEMA: ClassVar[dict[str, Any]] = {
        "bsonType": "object",
        "additionalProperties": False,
        "required": ["_id", "name"],
        "properties": {
            "_id": {"bsonType": "int"},
            "name": {"bsonType": "string"},
            "gender": {"enum": [gender.value for gender in Gender.known()]},
        },
    }

    @classmethod
    def plan(cls, tables: TableSet) -> TablePlanDto:
        return TablePlanDto(
            cls.NAME, [cls._document(row) for row in DriverRows.of(tables["people"])]
        )

    @staticmethod
    def _document(row: dict[str, Any]) -> dict[str, Any]:
        """An unknown gender is left out, not stored as null."""
        document: dict[str, Any] = {"_id": row["person_id"], "name": row["name"]}
        if row["gender"] is not None:
            document["gender"] = row["gender"]
        return document
