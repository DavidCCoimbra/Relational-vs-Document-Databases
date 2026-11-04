"""Credits tables in MySQL (ADR 0013) and their conversion from Parquet."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import CHAR, Column, ForeignKey, Integer, SmallInteger, String, Table

from bda.etl.batches import TablePlan
from bda.etl.steps import records
from bda.infrastructure.mysql import metadata

if TYPE_CHECKING:
    from bda.etl.contracts import TableSet

people = Table(
    "people",
    metadata,
    Column("person_id", Integer, primary_key=True, autoincrement=False),
    Column("name", String(255), nullable=False),
    Column("gender", SmallInteger),
)

cast_credits = Table(
    "cast_credits",
    metadata,
    Column("credit_id", CHAR(24), primary_key=True),
    Column("movie_id", ForeignKey("movies.movie_id", ondelete="RESTRICT"), nullable=False),
    Column("person_id", ForeignKey("people.person_id", ondelete="RESTRICT"), nullable=False),
    Column("character_name", String(512), nullable=False),
    Column("cast_order", Integer, nullable=False),
)

crew_credits = Table(
    "crew_credits",
    metadata,
    Column("credit_id", CHAR(24), primary_key=True),
    Column("movie_id", ForeignKey("movies.movie_id", ondelete="RESTRICT"), nullable=False),
    Column("person_id", ForeignKey("people.person_id", ondelete="RESTRICT"), nullable=False),
    Column("department", String(64), nullable=False),
    Column("job", String(128), nullable=False),
)


def people_plan(tables: TableSet) -> TablePlan:
    return TablePlan("people", records(tables["people"]))


def credit_plans(tables: TableSet) -> list[TablePlan]:
    cast = records(
        tables["cast_credits"].rename(
            columns={"character": "character_name", "order": "cast_order"}
        )
    )
    return [
        TablePlan("cast_credits", cast),
        TablePlan("crew_credits", records(tables["crew_credits"])),
    ]
