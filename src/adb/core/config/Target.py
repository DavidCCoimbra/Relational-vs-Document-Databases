from __future__ import annotations

from enum import StrEnum


class Target(StrEnum):
    MYSQL = "mysql"
    MONGO = "mongo"

    @classmethod
    def all(cls) -> tuple[Target, ...]:
        return tuple(cls)
