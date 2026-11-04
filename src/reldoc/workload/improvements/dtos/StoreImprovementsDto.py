from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from reldoc.workload.improvements.enums.Improvement import Improvement

if TYPE_CHECKING:
    from collections.abc import Collection


@dataclass(frozen=True, slots=True)
class StoreImprovementsDto:
    single_query_movie_page: bool = False
    stored_average: bool = False

    @classmethod
    def from_numbers(cls, numbers: Collection[int]) -> StoreImprovementsDto:
        chosen = {Improvement(number) for number in numbers}
        return cls(
            Improvement.SINGLE_QUERY_MOVIE_PAGE in chosen, Improvement.STORED_AVERAGE in chosen
        )

    @classmethod
    def all(cls) -> StoreImprovementsDto:
        return cls.from_numbers(Improvement.all())
