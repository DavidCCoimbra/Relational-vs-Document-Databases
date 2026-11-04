from __future__ import annotations

from datetime import datetime

import pandas as pd
from sqlalchemy import CheckConstraint

from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection
from reldoc.ratings.mysql.RatingsRows import RatingsRows
from reldoc.ratings.mysql.RatingsTables import RatingsTables


def test_both_tables_are_in_the_shared_metadata() -> None:
    assert RatingsTables.users is MySQLConnection.metadata.tables["users"]
    assert RatingsTables.ratings is MySQLConnection.metadata.tables["ratings"]


def test_a_user_can_rate_a_movie_only_once() -> None:
    key = [column.name for column in RatingsTables.ratings.primary_key]

    assert key == ["user_id", "movie_id"]


def test_ratings_go_with_their_user_but_never_take_a_movie_away() -> None:
    actions = {fk.target_fullname: fk.ondelete for fk in RatingsTables.ratings.foreign_keys}

    assert actions == {"users.user_id": "CASCADE", "movies.movie_id": "RESTRICT"}


def test_ratings_are_half_steps_between_half_and_five() -> None:
    [check] = [c for c in RatingsTables.ratings.constraints if isinstance(c, CheckConstraint)]

    assert "BETWEEN 0.5 AND 5" in str(check.sqltext)


def test_rows_keep_the_parquet_columns() -> None:
    tables = {
        "users": pd.DataFrame({"user_id": [1], "rating_count": [2], "rating_sum": [7.5]}),
        "ratings": pd.DataFrame(
            {
                "user_id": [1],
                "movie_id": [862],
                "rating": [4.0],
                "rated_at": [datetime(2020, 1, 1)],  # noqa: DTZ001 - as stored
            }
        ),
    }

    assert RatingsRows.users(tables).rows == [{"user_id": 1, "rating_count": 2, "rating_sum": 7.5}]
    assert RatingsRows.ratings(tables).name == "ratings"
    assert RatingsRows.ratings(tables).rows[0]["movie_id"] == 862
