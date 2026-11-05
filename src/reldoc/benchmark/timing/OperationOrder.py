from __future__ import annotations

import re
from typing import ClassVar


class OperationOrder:
    """R1 to R10, then W1 to W4: by kind, then by number, never as text (where R10 comes second)."""

    NAME: ClassVar[re.Pattern[str]] = re.compile(r"^([A-Z]+)(\d+)$")
    KINDS: ClassVar[tuple[str, ...]] = ("R", "W")

    @classmethod
    def key(cls, operation: str) -> tuple[int, int, str]:
        match = cls.NAME.match(operation)
        if match is None:
            return (len(cls.KINDS), 0, operation)
        kind, number = match.groups()
        rank = cls.KINDS.index(kind) if kind in cls.KINDS else len(cls.KINDS)
        return (rank, int(number), operation)

    @classmethod
    def sort(cls, operations: list[str]) -> list[str]:
        return sorted(dict.fromkeys(operations), key=cls.key)
