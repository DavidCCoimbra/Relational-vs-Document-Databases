from __future__ import annotations

from enum import StrEnum


class DataLevel(StrEnum):
    BASE = "100k"
    MEDIUM = "1m"
    LARGE = "10m"
    FULL = "full"

    @property
    def rating_target(self) -> int | None:
        targets = {
            DataLevel.BASE: 100_000,
            DataLevel.MEDIUM: 1_000_000,
            DataLevel.LARGE: 10_000_000,
        }

        return targets.get(self)
