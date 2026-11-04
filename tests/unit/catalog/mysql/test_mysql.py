from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint

from reldoc.catalog.mysql.CatalogRows import CatalogRows
from reldoc.catalog.mysql.CatalogTables import CatalogTables
from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection

if TYPE_CHECKING:
    import pandas as pd


# --- CatalogTables ----------------------------------------------------------


def test_every_catalog_table_is_in_the_shared_metadata() -> None:
    names = {
        "collections",
        "genres",
        "companies",
        "keywords",
        "movies",
        "movie_genres",
        "movie_companies",
        "movie_keywords",
    }

    assert names <= set(MySQLConnection.metadata.tables)
    assert CatalogTables.movies is MySQLConnection.metadata.tables["movies"]


def test_link_tables_have_a_composite_key_and_two_foreign_keys() -> None:
    table = CatalogTables.movie_genres

    assert [column.name for column in table.primary_key] == ["movie_id", "genre_id"]
    assert {fk.target_fullname for fk in table.foreign_keys} == {
        "movies.movie_id",
        "genres.genre_id",
    }


def test_movies_point_to_their_collection() -> None:
    [fk] = CatalogTables.movies.c.collection_id.foreign_keys

    assert fk.target_fullname == "collections.collection_id"


def test_the_rating_count_can_never_be_negative() -> None:
    checks = [c for c in CatalogTables.movies.constraints if isinstance(c, CheckConstraint)]

    assert [str(c.sqltext) for c in checks] == ["rating_count >= 0"]


def test_only_the_title_and_the_totals_are_required() -> None:
    required = {c.name for c in CatalogTables.movies.columns if not c.nullable}

    assert required == {"movie_id", "title", "rating_count", "rating_sum"}


# --- CatalogRows ------------------------------------------------------------


def test_the_plans_come_in_foreign_key_order(movies: pd.DataFrame) -> None:
    dictionaries, movie_plans, links = CatalogRows.plans({"movies": movies})

    assert [p.name for p in dictionaries] == ["collections", "genres", "companies", "keywords"]
    assert [p.name for p in movie_plans] == ["movies"]
    assert [p.name for p in links] == ["movie_genres", "movie_companies", "movie_keywords"]


def test_dictionaries_have_one_sorted_row_per_id(movies: pd.DataFrame) -> None:
    dictionaries, _, _ = CatalogRows.plans({"movies": movies})
    genres = dictionaries[1].rows

    assert genres == [{"genre_id": 16, "name": "Animation"}, {"genre_id": 35, "name": "Comedy"}]


def test_movie_rows_have_no_nested_columns_and_point_to_the_collection(
    movies: pd.DataFrame,
) -> None:
    _, [movie_plan], _ = CatalogRows.plans({"movies": movies})
    toy_story, jumanji = movie_plan.rows

    assert not set(toy_story) & set(CatalogRows.NESTED)
    assert toy_story["collection_id"] == 10194
    assert jumanji["collection_id"] is None


def test_link_rows_pair_each_movie_with_each_item(movies: pd.DataFrame) -> None:
    _, _, links = CatalogRows.plans({"movies": movies})
    movie_genres = links[0].rows

    assert movie_genres == [
        {"movie_id": 862, "genre_id": 16},
        {"movie_id": 862, "genre_id": 35},
        {"movie_id": 8844, "genre_id": 35},
    ]
