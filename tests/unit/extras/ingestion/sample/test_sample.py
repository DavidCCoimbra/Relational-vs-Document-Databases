from __future__ import annotations

import pandas as pd

from reldoc.extras.ingestion.sample.SampleChecker import SampleChecker


def ratings(per_movie: dict[int, list[float]]) -> pd.DataFrame:
    rows = [
        {"userId": user, "movieId": movie, "rating": rating}
        for movie, values in per_movie.items()
        for user, rating in enumerate(values)
    ]
    return pd.DataFrame(rows)


def test_the_population_has_no_rank_correlation() -> None:
    population = ratings({1: [4.0] * 30, 2: [2.0] * 30})

    stats = SampleChecker.describe(population, population, None)

    assert stats.seed is None
    assert stats.rank_correlation is None
    assert stats.ratings == 60
    assert stats.mean_rating == 3.0


def test_a_sample_that_keeps_the_ranking_correlates_fully() -> None:
    population = ratings({1: [5.0] * 40, 2: [3.0] * 40, 3: [1.0] * 40})
    sample = ratings({1: [5.0] * 25, 2: [3.0] * 25, 3: [1.0] * 25})

    stats = SampleChecker.describe(sample, population, seed=7)

    assert stats.ranked_movies == 3
    assert stats.rank_correlation == 1.0


def test_movies_with_too_few_ratings_are_not_ranked() -> None:
    few = SampleChecker.RANKED_MIN_RATINGS - 1
    population = ratings({1: [5.0] * 40, 2: [1.0] * 40})
    sample = ratings({1: [5.0] * few, 2: [1.0] * few})

    stats = SampleChecker.describe(sample, population, seed=1)

    assert stats.ranked_movies == 0
    assert stats.rank_correlation is None


def test_records_are_plain_dicts() -> None:
    population = ratings({1: [4.0] * 30})
    stats = SampleChecker.describe(population, population, None)

    [record] = SampleChecker.as_records([stats])

    assert record["ratings"] == 30
    assert record["seed"] is None
