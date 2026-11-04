from __future__ import annotations

from datetime import date, datetime

import pandas as pd
import pytest


@pytest.fixture
def clean_tables() -> dict[str, pd.DataFrame]:
    """The six clean tables of the Parquet set, as the domains' transformers leave them."""
    movies = pd.DataFrame(
        {
            "movie_id": [862],
            "movielens_id": [1],
            "title": ["Toy Story"],
            "release_date": [date(1995, 10, 30)],
            "rating_count": [2],
            "rating_sum": [9.0],
            "collection": [{"id": 10194, "name": "Toy Story Collection"}],
            "genres": [[{"id": 16, "name": "Animation"}]],
            "companies": [[{"id": 3, "name": "Pixar"}]],
            "keywords": [[]],
            "main_cast": [
                [{"person_id": 31, "name": "Tom Hanks", "character": "Woody", "order": 0}]
            ],
            "directors": [[{"person_id": 7879, "name": "John Lasseter"}]],
        }
    )
    return {
        "movies": movies,
        "users": pd.DataFrame(
            {
                "user_id": [1, 2],
                "rating_count": [1, 1],
                "rating_sum": [4.0, 5.0],
                "longitude": [-9.14, 2.35],
                "latitude": [38.72, 48.86],
            }
        ),
        "ratings": pd.DataFrame(
            {
                "user_id": [1, 2],
                "movie_id": [862, 862],
                "rating": [4.0, 5.0],
                "rated_at": [datetime(2020, 1, 1), datetime(2020, 1, 2)],  # noqa: DTZ001 - as stored
            }
        ),
        "people": pd.DataFrame(
            {"person_id": [31, 7879], "name": ["Tom Hanks", "John Lasseter"], "gender": [2, 2]}
        ),
        "cast_credits": pd.DataFrame(
            {
                "credit_id": ["c1"],
                "movie_id": [862],
                "person_id": [31],
                "character": ["Woody"],
                "order": [0],
            }
        ),
        "crew_credits": pd.DataFrame(
            {
                "credit_id": ["w1"],
                "movie_id": [862],
                "person_id": [7879],
                "department": ["Directing"],
                "job": ["Director"],
            }
        ),
    }
