"""What tests and measurements need beyond the workload.

Kept out of `MovieStore` on purpose: the cache wraps that port and must never see an unsafe write.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

from bda.workload.store import MovieStore

if TYPE_CHECKING:
    from bda.workload.model import MovieId


@dataclass(frozen=True, slots=True)
class Contention:
    """Counters that grow over time. They mean different things in each database (ADR 0019).

    MySQL mostly waits for locks; MongoDB aborts and retries. So each reports what applies to it,
    and `None` means the concept does not exist there.
    """

    retried_transactions: int
    lock_waits: int | None = None
    lock_wait_ms: int | None = None
    aborted_transactions: int | None = None

    def since(self, earlier: Contention) -> Contention:
        def delta(now: int | None, before: int | None) -> int | None:
            return None if now is None or before is None else now - before

        return Contention(
            self.retried_transactions - earlier.retried_transactions,
            delta(self.lock_waits, earlier.lock_waits),
            delta(self.lock_wait_ms, earlier.lock_wait_ms),
            delta(self.aborted_transactions, earlier.aborted_transactions),
        )


class StoreProbe(ABC):
    @abstractmethod
    def total_mismatches(self) -> int:
        """How many movies and users have stored totals that disagree with their ratings."""

    @abstractmethod
    def contention(self) -> Contention:
        """Counters since the server and this store started."""

    @abstractmethod
    def movie_rating_count(self, movie_id: MovieId) -> int:
        """The stored counter, read directly."""

    @abstractmethod
    def set_rating_count_unsafely(self, movie_id: MovieId, value: int) -> None:
        """Overwrite the counter with no transaction. Wrong on purpose (ADR 0019)."""

    @abstractmethod
    def increment_rating_count(self, movie_id: MovieId) -> None:
        """The atomic increment the workload uses, for comparison with the unsafe one."""

    @abstractmethod
    def delete_movie(self, movie_id: MovieId) -> None:
        """Remove a movie with no ratings, in one transaction. Measured as the cost of indexes."""

    @abstractmethod
    def connect(self) -> None:
        """Open every connection the operations use, so none opens while measuring."""


class ProbedStore(MovieStore, StoreProbe, ABC):
    """A store that can also be inspected. Only tests and benchmarks ask for this type."""
