from __future__ import annotations

from datetime import date

import pandas as pd
import pytest


@pytest.fixture
def movies() -> pd.DataFrame:
    """The Parquet `movies` table as `BuildMoviesTransformer` leaves it: two nested movies."""
    return pd.DataFrame(
        {
            "movie_id": [862, 8844],
            "movielens_id": [1, 2],
            "imdb_id": ["tt0114709", "tt0113497"],
            "title": ["Toy Story", "Jumanji"],
            "release_date": [date(1995, 10, 30), None],
            "budget": pd.array([30_000_000, None], dtype="Int64"),
            "revenue": pd.array([373_554_033, None], dtype="Int64"),
            "rating_count": [2, 1],
            "rating_sum": [9.0, 3.5],
            "collection": [{"id": 10194, "name": "Toy Story Collection"}, None],
            "genres": [
                [{"id": 16, "name": "Animation"}, {"id": 35, "name": "Comedy"}],
                [{"id": 35, "name": "Comedy"}],
            ],
            "companies": [[{"id": 3, "name": "Pixar"}], []],
            "keywords": [[], [{"id": 10090, "name": "board game"}]],
        }
    )
