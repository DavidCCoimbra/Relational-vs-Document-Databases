from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from typing import Any, ClassVar


class PlainValue:
    DIGITS: ClassVar[int] = 6
    """Enough to tell two averages apart, few enough to forgive how each database divides."""

    @classmethod
    def of(cls, value: Any) -> Any:  # noqa: ANN401 - any query result
        if is_dataclass(value) and not isinstance(value, type):
            return cls.of(asdict(value))
        if isinstance(value, dict):
            return {str(key): cls.of(item) for key, item in value.items()}
        if isinstance(value, list | tuple):
            return [cls.of(item) for item in value]
        if isinstance(value, datetime | date):
            return value.isoformat()
        if isinstance(value, float):
            return round(value, cls.DIGITS)
        return value
