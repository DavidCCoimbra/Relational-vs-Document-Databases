from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class NearbyGenreDto:
    genre: str
    rating_count: int
    average_rating: float
    users: int
