from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from reldoc.framework.core.errors.InvalidValueError import InvalidValueError


@dataclass(frozen=True, slots=True)
class Rating:
    MIN: ClassVar[float] = 0.5
    MAX: ClassVar[float] = 5.0

    value: float

    def __post_init__(self) -> None:
        if not self.MIN <= self.value <= self.MAX or (self.value * 2) % 1:
            msg = f"invalid rating: {self.value}"
            raise InvalidValueError(msg)
