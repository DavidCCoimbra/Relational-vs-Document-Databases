from __future__ import annotations

from datetime import UTC, datetime
from typing import ClassVar


class RecordName:
    FORMAT: ClassVar[str] = "%Y_%m_%d_%H%M%S"

    @classmethod
    def of(cls, name: str, at: datetime | None = None) -> str:
        moment = at or datetime.now(UTC)
        return f"{moment:{cls.FORMAT}}_{name}"

    @staticmethod
    def pattern(name: str) -> str:
        return f"*_{name}"
