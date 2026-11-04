from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest
from sqlalchemy.dialects import mysql
from sqlalchemy.schema import CreateTable

from reldoc.framework.core.config.enums.Target import Target
from reldoc.ingestion.mysql.enums.BulkLoad import BulkLoad
from reldoc.ingestion.mysql.MySQLLoader import MySQLLoader
from reldoc.ingestion.mysql.MySQLLoadPlan import MySQLLoadPlan
from reldoc.ingestion.mysql.MySQLSchema import MySQLSchema

if TYPE_CHECKING:
    import pandas as pd
    from sqlalchemy.engine import Engine

TABLES = {
    "collections", "genres", "companies", "keywords", "movies",
    "movie_genres", "movie_companies", "movie_keywords",
    "people", "cast_credits", "crew_credits", "users", "ratings",
}  # fmt: skip


# --- MySQLSchema ------------------------------------------------------------


def test_the_schema_has_the_thirteen_tables_of_the_three_domains() -> None:
    assert {table.name for table in MySQLSchema.tables()} == TABLES


def test_tables_come_in_dependency_order() -> None:
    names = [table.name for table in MySQLSchema.tables()]

    assert names.index("movies") < names.index("ratings")
    assert names.index("people") < names.index("cast_credits")
    assert names.index("genres") < names.index("movie_genres")


def test_the_sql_script_creates_every_table() -> None:
    script = MySQLSchema.create_sql()

    assert script.startswith("-- Generated from the tables in the code")
    assert script.count("CREATE TABLE") == len(TABLES)


def test_one_foreign_key_statement_per_table_that_has_keys() -> None:
    statements = MySQLSchema.foreign_key_statements(mysql.dialect())
    [ratings] = [s for s in statements if s.startswith("ALTER TABLE ratings ")]

    assert len(statements) == len({s.split()[2] for s in statements})
    assert ratings.count("ADD FOREIGN KEY") == 2


def test_building_the_statements_keeps_the_keys_in_the_metadata() -> None:
    MySQLSchema.foreign_key_statements(mysql.dialect())

    created = str(CreateTable(MySQLSchema.table("ratings")).compile(dialect=mysql.dialect()))
    assert "FOREIGN KEY" in created


# --- MySQLLoadPlan ----------------------------------------------------------


def test_the_plan_has_three_levels_in_foreign_key_order(
    clean_tables: dict[str, pd.DataFrame],
) -> None:
    dictionaries, movies, dependents = MySQLLoadPlan.levels(clean_tables)

    assert {p.name for p in dictionaries} == {
        "collections", "genres", "companies", "keywords", "people", "users",
    }  # fmt: skip
    assert [p.name for p in movies] == ["movies"]
    assert {p.name for p in dependents} == {
        "movie_genres", "movie_companies", "movie_keywords",
        "cast_credits", "crew_credits", "ratings",
    }  # fmt: skip


def test_the_plan_covers_every_table(clean_tables: dict[str, pd.DataFrame]) -> None:
    planned = {plan.name for level in MySQLLoadPlan.levels(clean_tables) for plan in level}

    assert planned == TABLES


# --- MySQLLoader ------------------------------------------------------------


def loader(bulk: BulkLoad) -> tuple[MySQLLoader, MagicMock]:
    engine = MagicMock()
    return MySQLLoader(engine, batch_size=10, workers=1, bulk=bulk), engine


def executed(engine: MagicMock) -> list[object]:
    connection = engine.begin.return_value.__enter__.return_value
    return [c.args[0] for c in connection.execute.call_args_list]


def test_the_target_is_mysql() -> None:
    assert loader(BulkLoad.NONE)[0].target is Target.MYSQL


def test_the_main_load_writes_with_every_check_on() -> None:
    mysql_loader, engine = loader(BulkLoad.NONE)

    mysql_loader._write("users", [{"user_id": 1}])

    statements = executed(engine)
    assert len(statements) == 1
    assert MySQLLoader.CHECKS_OFF not in statements


@pytest.mark.parametrize("bulk", [BulkLoad.CHECKS_OFF, BulkLoad.CONSTRAINTS_AFTER])
def test_bulk_modes_turn_the_checks_off_and_always_back_on(bulk: BulkLoad) -> None:
    mysql_loader, engine = loader(bulk)
    connection = engine.begin.return_value.__enter__.return_value
    connection.execute.side_effect = [None, RuntimeError("insert failed"), None]

    with pytest.raises(RuntimeError):
        mysql_loader._write("users", [{"user_id": 1}])

    statements = executed(engine)
    assert statements[0] is MySQLLoader.CHECKS_OFF
    assert statements[-1] is MySQLLoader.CHECKS_ON


def test_expected_counts_come_from_the_plan(clean_tables: dict[str, pd.DataFrame]) -> None:
    mysql_loader, _ = loader(BulkLoad.NONE)

    counts = mysql_loader.expected_counts(clean_tables)

    assert counts["ratings"] == 2
    assert counts["movie_genres"] == 1
    assert set(counts) == TABLES


def test_the_engine_is_never_touched_before_prepare() -> None:
    engine: Engine = MagicMock()

    MySQLLoader(engine, batch_size=10, workers=1)

    assert not engine.mock_calls  # type: ignore[attr-defined]


def test_finishing_refreshes_the_statistics_of_every_table() -> None:
    mysql_loader, engine = loader(BulkLoad.NONE)

    mysql_loader.finish()

    connection = engine.connect.return_value.__enter__.return_value
    analyzed = [str(c.args[0]) for c in connection.execute.call_args_list]
    assert analyzed == [f"ANALYZE TABLE {table.name}" for table in MySQLSchema.tables()]
