from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ContentionDto:
    """MySQL mostly waits for locks; MongoDB aborts and retries. Each reports what applies to it,
    and `None` means the concept does not exist there."""

    retried_transactions: int
    lock_waits: int | None = None
    lock_wait_ms: int | None = None
    aborted_transactions: int | None = None

    @classmethod
    def between(cls, earlier: ContentionDto, later: ContentionDto) -> ContentionDto:
        return cls(
            later.retried_transactions - earlier.retried_transactions,
            cls._delta(later.lock_waits, earlier.lock_waits),
            cls._delta(later.lock_wait_ms, earlier.lock_wait_ms),
            cls._delta(later.aborted_transactions, earlier.aborted_transactions),
        )

    @staticmethod
    def _delta(now: int | None, before: int | None) -> int | None:
        return None if now is None or before is None else now - before
