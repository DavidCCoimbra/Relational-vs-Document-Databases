from __future__ import annotations

from enum import IntEnum


class MySQLErrorCode(IntEnum):
    DUPLICATE_KEY = 1062
    MISSING_PARENT = 1452
    LOCK_WAIT_TIMEOUT = 1205
    DEADLOCK = 1213

    @classmethod
    def retryable(cls) -> frozenset[MySQLErrorCode]:
        """Conflicts between transactions: the same write succeeds if it runs again."""
        return frozenset({cls.LOCK_WAIT_TIMEOUT, cls.DEADLOCK})
