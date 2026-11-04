from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SampleStatsDto:
    seed: int | None
    ratings: int
    users: int
    movies: int
    median_ratings_per_user: float
    mean_rating: float
    ranked_movies: int
    rank_correlation: float | None
