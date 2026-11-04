"""The optional query and schema improvements, off by default so the baseline stays (ADR 0021)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Collection


class Improvement(IntEnum):
    """Integers, so states read as numbers in the manifests, like the index groups."""

    SINGLE_QUERY_MOVIE_PAGE = 1
    STORED_AVERAGE = 2


ALL_IMPROVEMENTS = tuple(Improvement)


@dataclass(frozen=True, slots=True)
class StoreImprovements:
    single_query_movie_page: bool = False
    stored_average: bool = False

    @classmethod
    def from_numbers(cls, numbers: Collection[int]) -> StoreImprovements:
        chosen = {Improvement(number) for number in numbers}
        return cls(
            Improvement.SINGLE_QUERY_MOVIE_PAGE in chosen, Improvement.STORED_AVERAGE in chosen
        )

    @classmethod
    def all(cls) -> StoreImprovements:
        return cls(single_query_movie_page=True, stored_average=True)
