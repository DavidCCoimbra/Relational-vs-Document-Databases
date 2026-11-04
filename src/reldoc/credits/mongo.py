"""`credits` and `people` collections in MongoDB (ADR 0016) and their conversion from Parquet."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from bda.etl.batches import TablePlan
from bda.etl.steps import records

if TYPE_CHECKING:
    from bda.etl.contracts import TableSet

CREDITS_SCHEMA: dict[str, Any] = {
    "bsonType": "object",
    "additionalProperties": False,
    "required": ["_id", "movie_id", "person_id", "type"],
    "properties": {
        "_id": {"bsonType": "string"},
        "movie_id": {"bsonType": "int"},
        "person_id": {"bsonType": "int"},
        "type": {"enum": ["cast", "crew"]},
        "character": {"bsonType": "string"},
        "order": {"bsonType": "int"},
        "department": {"bsonType": "string"},
        "job": {"bsonType": "string"},
    },
}

PEOPLE_SCHEMA: dict[str, Any] = {
    "bsonType": "object",
    "additionalProperties": False,
    "required": ["_id", "name"],
    "properties": {
        "_id": {"bsonType": "int"},
        "name": {"bsonType": "string"},
        "gender": {"enum": [1, 2]},
    },
}


def people_plan(tables: TableSet) -> TablePlan:
    documents = []
    for row in records(tables["people"]):
        doc = {"_id": row["person_id"], "name": row["name"]}
        if row["gender"] is not None:
            doc["gender"] = row["gender"]
        documents.append(doc)
    return TablePlan("people", documents)


def credits_plan(tables: TableSet) -> TablePlan:
    documents: list[dict[str, Any]] = []
    for kind, table in (("cast", "cast_credits"), ("crew", "crew_credits")):
        for row in records(tables[table]):
            credit_id = row.pop("credit_id")
            documents.append({"_id": credit_id, "type": kind, **row})
    return TablePlan("credits", documents)
