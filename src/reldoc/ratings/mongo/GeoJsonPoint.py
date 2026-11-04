from __future__ import annotations

from typing import Any, ClassVar


class GeoJsonPoint:
    SCHEMA: ClassVar[dict[str, Any]] = {
        "bsonType": "object",
        "additionalProperties": False,
        "required": ["type", "coordinates"],
        "properties": {
            "type": {"enum": ["Point"]},
            "coordinates": {
                "bsonType": "array",
                "minItems": 2,
                "maxItems": 2,
                "items": {"bsonType": "double"},
            },
        },
    }

    @staticmethod
    def of(longitude: float, latitude: float) -> dict[str, Any]:
        return {"type": "Point", "coordinates": [float(longitude), float(latitude)]}
