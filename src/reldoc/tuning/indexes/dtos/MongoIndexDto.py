from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MongoIndexDto:
    name: str
    collection: str
    keys: tuple[tuple[str, int | str], ...]
