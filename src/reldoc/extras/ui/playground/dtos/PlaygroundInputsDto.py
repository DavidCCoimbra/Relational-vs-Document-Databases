from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PlaygroundInputsDto:
    genre: str = "Drama"
    year: int = 1995
    language: str = ""
    limit: int = 20
    min_ratings: int = 20
    top_genres: int = 5
    user_id: int = 1
    movie_id: int = 862
    person_id: int = 31
    longitude: float = -9.14
    latitude: float = 38.72
    radius_km: float = 100.0
    nearby_min_ratings: int = 5
