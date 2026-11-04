from __future__ import annotations

from enum import StrEnum


class Target(StrEnum):
    MYSQL = "mysql"
    MONGO = "mongo"

    @property
    def label(self) -> str:
        labels = {
            Target.MYSQL: "MySQL",
            Target.MONGO: "MongoDB",
        }
        return labels[self]

    @classmethod
    def all(cls) -> tuple[Target, ...]:
        return tuple(cls)
