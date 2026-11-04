from __future__ import annotations


class RatingAverage:
    @staticmethod
    def of(rating_sum: float, rating_count: int) -> float | None:
        return rating_sum / rating_count if rating_count else None
