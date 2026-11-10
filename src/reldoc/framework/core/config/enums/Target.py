from __future__ import annotations

from enum import StrEnum


class Target(StrEnum):
    MYSQL = "mysql"
    MONGO = "mongo"

    @property
    def label(self) -> str:
        match self:
            case Target.MYSQL:
                return "MySQL"
            case Target.MONGO:
                return "MongoDB"

    @classmethod
    def all(cls) -> tuple[Target, ...]:
        return tuple(cls)
