from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class NearbyPairDto:
    director_id: int
    director: str
    actor_id: int
    actor: str
    genre: str
    rating_count: int
    average_rating: float
    users: int
