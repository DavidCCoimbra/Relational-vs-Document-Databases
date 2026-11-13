from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, ClassVar

if TYPE_CHECKING:
    from collections.abc import Sequence

type Totals = dict[int, tuple[int, float]]
type MovieFields = dict[str, Any]
type Locations = dict[int, tuple[float, float]]
type RatingValues = dict[tuple[int, int], tuple[float, str]]
type CreditFields = dict[str, tuple[Any, ...]]


class IVerifyReader(ABC):
    BY_MOVIE: ClassVar[str] = "by_movie"
    BY_USER: ClassVar[str] = "by_user"
    STORED_MOVIES: ClassVar[str] = "stored_movies"
    STORED_USERS: ClassVar[str] = "stored_users"

    @abstractmethod
    def counts(self) -> dict[str, int]: ...

    @abstractmethod
    def totals(self) -> dict[str, Totals]: ...

    @abstractmethod
    def movies(self, sample: Sequence[int]) -> dict[int, MovieFields]: ...

    @abstractmethod
    def locations(self) -> Locations: ...

    @abstractmethod
    def ratings(self, sample: Sequence[int]) -> RatingValues: ...

    @abstractmethod
    def credits(self, sample: Sequence[int]) -> CreditFields: ...
