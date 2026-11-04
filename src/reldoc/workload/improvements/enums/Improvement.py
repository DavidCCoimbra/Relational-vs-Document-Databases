from __future__ import annotations

from enum import IntEnum


class Improvement(IntEnum):
    """Integers, so states read as numbers in the manifests, like the index groups."""

    SINGLE_QUERY_MOVIE_PAGE = 1
    STORED_AVERAGE = 2

    @classmethod
    def all(cls) -> tuple[Improvement, ...]:
        return tuple(cls)
