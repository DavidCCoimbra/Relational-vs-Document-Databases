from __future__ import annotations

import random
import time
from typing import TYPE_CHECKING

from reldoc.workload.errors.InvalidValueError import InvalidValueError

if TYPE_CHECKING:
    from collections.abc import Callable


class RetryPolicy:
    """Exponential backoff with jitter, as in MongoDB, but bounded by attempts."""

    def __init__(
        self, max_attempts: int = 20, first_delay_s: float = 0.005, max_delay_s: float = 0.1
    ) -> None:
        if max_attempts < 1:
            msg = f"max_attempts must be at least 1, not {max_attempts}"
            raise InvalidValueError(msg)
        self.max_attempts = max_attempts
        self.first_delay_s = first_delay_s
        self.max_delay_s = max_delay_s

    def delay_limit(self, attempt: int) -> float:
        return min(self.max_delay_s, self.first_delay_s * 2.0**attempt)

    def run(
        self,
        operation: Callable[[], None],
        *,
        is_retryable: Callable[[Exception], bool],
        on_retry: Callable[[], None],
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        for attempt in range(self.max_attempts):
            try:
                operation()
            except Exception as exc:
                if not is_retryable(exc) or attempt == self.max_attempts - 1:
                    raise
                on_retry()
                sleep(random.uniform(0, self.delay_limit(attempt)))  # noqa: S311 - timing
            else:
                return
