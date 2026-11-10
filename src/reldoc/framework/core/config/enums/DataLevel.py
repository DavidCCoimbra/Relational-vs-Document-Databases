from __future__ import annotations

from enum import StrEnum


class DataLevel(StrEnum):
    BASE = "100k"

    @property
    def rating_target(self) -> int:
        return 100_000
