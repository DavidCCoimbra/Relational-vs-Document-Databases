from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from bson import Int64

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection

if TYPE_CHECKING:
    import pandas as pd


def test_the_plan_targets_the_movies_collection(movies: pd.DataFrame) -> None:
    plan = MoviesCollection.plan({"movies": movies})

    assert plan.name == "movies"
    assert len(plan.rows) == 2


def test_the_movie_id_becomes_the_document_id(movies: pd.DataFrame) -> None:
    toy_story = MoviesCollection.plan({"movies": movies}).rows[0]

    assert toy_story["_id"] == 862
    assert "movie_id" not in toy_story


def test_null_fields_are_left_out_not_stored_as_null(movies: pd.DataFrame) -> None:
    jumanji = MoviesCollection.plan({"movies": movies}).rows[1]

    assert "release_date" not in jumanji
    assert "budget" not in jumanji
    assert "collection" not in jumanji


def test_money_is_stored_as_bson_long(movies: pd.DataFrame) -> None:
    toy_story = MoviesCollection.plan({"movies": movies}).rows[0]

    assert isinstance(toy_story["budget"], Int64)
    assert toy_story["revenue"] == 373_554_033


def test_dates_become_datetimes_at_midnight(movies: pd.DataFrame) -> None:
    toy_story = MoviesCollection.plan({"movies": movies}).rows[0]

    assert toy_story["release_date"] == datetime(1995, 10, 30)  # noqa: DTZ001 - as stored


def test_the_rating_sum_is_a_float(movies: pd.DataFrame) -> None:
    jumanji = MoviesCollection.plan({"movies": movies}).rows[1]

    assert jumanji["rating_sum"] == 3.5
    assert isinstance(jumanji["rating_sum"], float)


def test_nested_lists_stay_embedded(movies: pd.DataFrame) -> None:
    toy_story = MoviesCollection.plan({"movies": movies}).rows[0]

    assert toy_story["genres"][0] == {"id": 16, "name": "Animation"}
    assert toy_story["collection"] == {"id": 10194, "name": "Toy Story Collection"}


def test_every_document_field_is_declared_in_the_schema(movies: pd.DataFrame) -> None:
    declared = set(MoviesCollection.SCHEMA["properties"])

    for document in MoviesCollection.plan({"movies": movies}).rows:
        assert set(document) <= declared


def test_the_schema_requires_what_the_app_keeps_and_caps_the_cast() -> None:
    schema = MoviesCollection.SCHEMA

    assert schema["additionalProperties"] is False
    assert {"_id", "title", "rating_count", "rating_sum"} <= set(schema["required"])
    assert schema["properties"]["main_cast"]["maxItems"] == MoviesCollection.MAX_CAST
