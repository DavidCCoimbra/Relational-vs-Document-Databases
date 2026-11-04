from __future__ import annotations

from datetime import datetime

import pandas as pd

from reldoc.ratings.mongo.RatingsCollection import RatingsCollection
from reldoc.ratings.mongo.UsersCollection import UsersCollection

LISBON = {"type": "Point", "coordinates": [-9.14, 38.72]}

TABLES = {
    "users": pd.DataFrame(
        {
            "user_id": [1],
            "rating_count": [2],
            "rating_sum": [7],
            "longitude": [-9.14],
            "latitude": [38.72],
        }
    ),
    "ratings": pd.DataFrame(
        {
            "user_id": [1],
            "movie_id": [862],
            "rating": [4],
            "rated_at": [datetime(2020, 1, 1)],  # noqa: DTZ001 - as stored
        }
    ),
}


def test_a_user_document_has_the_id_and_float_totals() -> None:
    [user] = UsersCollection.plan(TABLES).rows

    assert user == {"_id": 1, "rating_count": 2, "rating_sum": 7.0, "location": LISBON}
    assert isinstance(user["rating_sum"], float)


def test_a_rating_document_is_keyed_by_the_user_and_movie_pair() -> None:
    [rating] = RatingsCollection.plan(TABLES).rows

    assert rating["_id"] == {"user_id": 1, "movie_id": 862}
    assert rating["rating"] == 4.0
    assert isinstance(rating["rating"], float)


def test_a_rating_keeps_a_copy_of_its_users_location() -> None:
    [rating] = RatingsCollection.plan(TABLES).rows

    assert rating["location"] == LISBON


def test_documents_match_their_schema_fields() -> None:
    for collection in (UsersCollection, RatingsCollection):
        plan = collection.plan(TABLES)
        assert plan.name == collection.NAME
        for document in plan.rows:
            assert set(document) == set(collection.SCHEMA["properties"])


def test_ratings_are_validated_in_half_steps() -> None:
    rating = RatingsCollection.SCHEMA["properties"]["rating"]

    assert (rating["minimum"], rating["maximum"], rating["multipleOf"]) == (0.5, 5, 0.5)
