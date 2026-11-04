from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class YearActivityDto:
    year: int
    rating_count: int
    average_rating: float
