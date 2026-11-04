from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

from reldoc.framework.core.errors.InvalidValueError import InvalidValueError

if TYPE_CHECKING:
    from collections.abc import Callable


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """Exponential backoff with jitter, as `with_transaction` does in MongoDB."""

    max_attempts: int = 20
    first_delay_s: float = 0.005
    max_delay_s: float = 0.1

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            msg = f"max_attempts must be at least 1, not {self.max_attempts}"
            raise InvalidValueError(msg)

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
