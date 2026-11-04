from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from reldoc.credits.enums.CreditType import CreditType
from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto
from reldoc.framework.etl.steps.DriverRows import DriverRows

if TYPE_CHECKING:
    from reldoc.framework.etl.contracts.TableSet import TableSet


class CreditsCollection:
    NAME: ClassVar[str] = "credits"

    SOURCES: ClassVar[dict[CreditType, str]] = {
        CreditType.CAST: "cast_credits",
        CreditType.CREW: "crew_credits",
    }

    SCHEMA: ClassVar[dict[str, Any]] = {
        "bsonType": "object",
        "additionalProperties": False,
        "required": ["_id", "movie_id", "person_id", "type"],
        "properties": {
            "_id": {"bsonType": "string"},
            "movie_id": {"bsonType": "int"},
            "person_id": {"bsonType": "int"},
            "type": {"enum": [kind.value for kind in CreditType]},
            "character": {"bsonType": "string"},
            "order": {"bsonType": "int"},
            "department": {"bsonType": "string"},
            "job": {"bsonType": "string"},
        },
    }

    @classmethod
    def plan(cls, tables: TableSet) -> TablePlanDto:
        documents: list[dict[str, Any]] = []

        for kind, table in cls.SOURCES.items():
            for row in DriverRows.of(tables[table]):
                credit_id = row.pop("credit_id")
                documents.append({"_id": credit_id, "type": kind.value, **row})

        return TablePlanDto(cls.NAME, documents)
