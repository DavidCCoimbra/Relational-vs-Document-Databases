from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from reldoc.catalog.mongo.MoviesCollection import MoviesCollection
from reldoc.tuning.average.MongoStoredAverage import MongoStoredAverage
from reldoc.tuning.average.MySQLStoredAverage import MySQLStoredAverage
from reldoc.workload.improvements.StoredAverageSchema import StoredAverageSchema
from reldoc.workload.model.queries.enums.MovieSort import MovieSort
from reldoc.workload.model.queries.MovieSearchQuery import MovieSearchQuery
from reldoc.workload.mysql.MySQLQueries import MySQLQueries


def test_tuning_creates_the_index_the_queries_force() -> None:
    search = MovieSearchQuery(sort=MovieSort.AVERAGE_RATING)
    sql = str(MySQLQueries.search_movies(search, stored_average=True).sql)

    assert f"FORCE INDEX ({MySQLStoredAverage.INDEX})" in sql
    assert MySQLStoredAverage.FIELD == MongoStoredAverage.FIELD == StoredAverageSchema.FIELD


def mysql(*, present: bool) -> tuple[MySQLStoredAverage, MagicMock]:
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value.execute.return_value.scalar.return_value = (
        1 if present else 0
    )
    return MySQLStoredAverage(engine), engine


def ddl(engine: MagicMock) -> list[str]:
    connection = engine.begin.return_value.__enter__.return_value
    return [str(c.args[0]) for c in connection.execute.call_args_list]


def test_mysql_adds_a_generated_column_and_its_index_when_missing() -> None:
    average, engine = mysql(present=False)

    average.apply()

    [statement] = ddl(engine)
    assert "ADD COLUMN average_rating DOUBLE GENERATED ALWAYS AS" in statement
    assert "ADD INDEX imp_movies_average (average_rating DESC, movie_id)" in statement


@pytest.mark.parametrize(("present", "method"), [(True, "apply"), (False, "remove")])
def test_mysql_does_nothing_when_already_in_that_state(
    present: bool,  # noqa: FBT001 - a pytest parameter
    method: str,
) -> None:
    average, engine = mysql(present=present)

    getattr(average, method)()

    assert ddl(engine) == []


def test_mysql_remove_drops_the_index_and_the_column() -> None:
    average, engine = mysql(present=True)

    average.remove()

    assert ddl(engine) == [
        "ALTER TABLE movies DROP INDEX imp_movies_average, DROP COLUMN average_rating"
    ]


def test_mongo_apply_allows_the_field_fills_it_and_indexes_it() -> None:
    database = MagicMock()
    average = MongoStoredAverage(database)

    average.apply()

    [command] = database.command.call_args_list
    schema = command.kwargs["validator"]["$jsonSchema"]
    assert schema["properties"]["average_rating"] == {"bsonType": ["double", "null"]}
    movies = database.__getitem__.return_value
    movies.update_many.assert_called_once()
    assert movies.create_index.call_args.kwargs["name"] == "imp_movies_genre_average"


def test_mongo_remove_puts_the_original_validator_back() -> None:
    database = MagicMock()
    database.__getitem__.return_value.list_indexes.return_value = [
        {"name": "imp_movies_genre_average"}
    ]

    MongoStoredAverage(database).remove()

    movies = database.__getitem__.return_value
    movies.drop_index.assert_called_once_with("imp_movies_genre_average")
    assert database.command.call_args.kwargs["validator"] == {
        "$jsonSchema": MoviesCollection.SCHEMA
    }
