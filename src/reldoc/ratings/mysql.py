"""Ratings tables in MySQL (ADRs 0012 and 0013) and their conversion from Parquet."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, Numeric, Table

from bda.etl.batches import TablePlan
from bda.etl.steps import records
from bda.infrastructure.mysql import metadata

if TYPE_CHECKING:
    from bda.etl.contracts import TableSet

users = Table(
    "users",
    metadata,
    Column("user_id", Integer, primary_key=True, autoincrement=False),
    Column("rating_count", Integer, nullable=False),
    Column("rating_sum", Numeric(12, 1), nullable=False),
    CheckConstraint("rating_count >= 0", name="users_rating_count_positive"),
)

ratings = Table(
    "ratings",
    metadata,
    Column("user_id", ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True),
    Column("movie_id", ForeignKey("movies.movie_id", ondelete="RESTRICT"), primary_key=True),
    Column("rating", Numeric(2, 1), nullable=False),
    Column("rated_at", DateTime, nullable=False),
    CheckConstraint(
        "rating BETWEEN 0.5 AND 5 AND MOD(rating * 2, 1) = 0", name="ratings_half_steps"
    ),
)


def users_plan(tables: TableSet) -> TablePlan:
    return TablePlan("users", records(tables["users"]))


def ratings_plan(tables: TableSet) -> TablePlan:
    return TablePlan("ratings", records(tables["ratings"]))
