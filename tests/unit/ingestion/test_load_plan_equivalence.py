"""Both databases load the same data, in the same order.

The names differ (13 MySQL tables, 5 MongoDB collections), so the plans are compared by entity:
each entity must be written at the same level, with the same number of rows, in both.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from reldoc.ingestion.mongo.MongoLoadPlan import MongoLoadPlan
from reldoc.ingestion.mysql.MySQLLoadPlan import MySQLLoadPlan

if TYPE_CHECKING:
    import pandas as pd

    from reldoc.framework.etl.batches.dtos.TablePlanDto import TablePlanDto

MYSQL_ENTITIES = {
    "people": "people",
    "users": "users",
    "movies": "movies",
    "ratings": "ratings",
    "cast_credits": "credits",
    "crew_credits": "credits",
}
MONGO_ENTITIES = {
    "people": "people",
    "users": "users",
    "movies": "movies",
    "ratings": "ratings",
    "credits": "credits",
}
EMBEDDED_IN_MONGO = {
    "collections": 0,
    "genres": 0,
    "companies": 0,
    "keywords": 0,
    "movie_genres": 2,
    "movie_companies": 2,
    "movie_keywords": 2,
}
"""MySQL-only tables (MongoDB embeds them in the movie), and the level each one must be in."""


def by_entity(
    levels: list[list[TablePlanDto]], entities: dict[str, str]
) -> dict[str, tuple[int, int]]:
    """Entity -> (level, rows), adding up the tables that make one entity."""
    found: dict[str, tuple[int, int]] = {}
    for level, plans in enumerate(levels):
        for plan in plans:
            entity = entities.get(plan.name)
            if entity is None:
                continue
            previous_level, rows = found.get(entity, (level, 0))
            assert previous_level == level, f"{entity} is split across levels"
            found[entity] = (level, rows + len(plan.rows))
    return found


@pytest.fixture
def plans(
    clean_tables: dict[str, pd.DataFrame],
) -> tuple[list[list[TablePlanDto]], list[list[TablePlanDto]]]:
    return MySQLLoadPlan.levels(clean_tables), MongoLoadPlan.levels(clean_tables)


def test_both_plans_have_the_same_levels(
    plans: tuple[list[list[TablePlanDto]], list[list[TablePlanDto]]],
) -> None:
    mysql, mongo = plans

    assert len(mysql) == len(mongo)


def test_every_entity_is_written_at_the_same_level_with_the_same_rows(
    plans: tuple[list[list[TablePlanDto]], list[list[TablePlanDto]]],
) -> None:
    mysql, mongo = plans

    assert by_entity(mysql, MYSQL_ENTITIES) == by_entity(mongo, MONGO_ENTITIES)


def test_every_table_and_collection_is_accounted_for(
    plans: tuple[list[list[TablePlanDto]], list[list[TablePlanDto]]],
) -> None:
    mysql, mongo = plans

    assert {p.name for level in mysql for p in level} == set(MYSQL_ENTITIES) | set(
        EMBEDDED_IN_MONGO
    )
    assert {p.name for level in mongo for p in level} == set(MONGO_ENTITIES)


def test_the_tables_mongodb_embeds_are_in_the_right_level(
    plans: tuple[list[list[TablePlanDto]], list[list[TablePlanDto]]],
) -> None:
    mysql, _ = plans
    levels = {p.name: level for level, plans in enumerate(mysql) for p in plans}

    assert {name: levels[name] for name in EMBEDDED_IN_MONGO} == EMBEDDED_IN_MONGO
