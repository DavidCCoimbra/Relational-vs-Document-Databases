from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Sequence

type Totals = dict[int, tuple[int, float]]
"""Per user or movie: the number of ratings and their sum."""
type MovieFields = dict[str, Any]
type Locations = dict[int, tuple[float, float]]
"""Per user: longitude and latitude."""


class IVerifyReader(ABC):
    @abstractmethod
    def counts(self) -> dict[str, int]:
        """Movies, users, ratings, people and credits, under the same names in both databases."""

    @abstractmethod
    def totals(self) -> dict[str, Totals]:
        """`by_movie` and `by_user` grouped from the ratings; `stored_movies` and `stored_users`
        as kept in the movie and user records."""

    @abstractmethod
    def movies(self, sample: Sequence[int]) -> dict[int, MovieFields]:
        """The same fields, with the same names and types, from either database."""

    @abstractmethod
    def locations(self) -> Locations: ...
