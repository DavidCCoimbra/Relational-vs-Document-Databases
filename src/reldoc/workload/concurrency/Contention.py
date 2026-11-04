from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Contention:
    """MySQL mostly waits for locks; MongoDB aborts and retries. Each reports what applies to it,
    and `None` means the concept does not exist there."""

    retried_transactions: int
    lock_waits: int | None = None
    lock_wait_ms: int | None = None
    aborted_transactions: int | None = None

    def since(self, earlier: Contention) -> Contention:
        return Contention(
            self.retried_transactions - earlier.retried_transactions,
            self._delta(self.lock_waits, earlier.lock_waits),
            self._delta(self.lock_wait_ms, earlier.lock_wait_ms),
            self._delta(self.aborted_transactions, earlier.aborted_transactions),
        )

    @staticmethod
    def _delta(now: int | None, before: int | None) -> int | None:
        return None if now is None or before is None else now - before
