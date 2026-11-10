from __future__ import annotations

import json
from typing import Any, ClassVar

from reldoc.ingestion.mongo.MongoLoadPlan import MongoLoadPlan


class MongoSchema:
    VALIDATION_LEVEL: ClassVar[str] = "strict"
    VALIDATION_ACTION: ClassVar[str] = "error"

    @classmethod
    def options(cls, schema: dict[str, Any]) -> dict[str, Any]:
        return {
            "validator": {"$jsonSchema": schema},
            "validationLevel": cls.VALIDATION_LEVEL,
            "validationAction": cls.VALIDATION_ACTION,
        }

    @classmethod
    def create_js(cls) -> str:
        statements = [
            f'db.getCollection("{name}").drop();\n'
            f'db.createCollection("{name}", {json.dumps(cls.options(schema), indent=2)});'
            for name, schema in MongoLoadPlan.SCHEMAS.items()
        ]
        header = (
            "// Generated from the collections in the code. Do not edit by hand.\n"
            "// It drops and recreates the five collections: run it on an empty database.\n"
            "// Run with: mongosh <connection string> collections.js\n\n"
        )
        return header + "\n\n".join(statements) + "\n"
