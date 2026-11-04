from __future__ import annotations

from enum import IntEnum


class Gender(IntEnum):
    UNKNOWN = 0
    FEMALE = 1
    MALE = 2

    @classmethod
    def known(cls) -> tuple[Gender, ...]:
        return tuple(gender for gender in cls if gender is not cls.UNKNOWN)
