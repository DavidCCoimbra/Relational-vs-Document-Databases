from __future__ import annotations

from typing import ClassVar

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, Numeric, Table

from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection
from reldoc.ratings.mysql.GeographicPoint import GeographicPoint


class RatingsTables:
    users: ClassVar[Table] = Table(
        "users",
        MySQLConnection.metadata,
        Column("user_id", Integer, primary_key=True, autoincrement=False),
        Column("rating_count", Integer, nullable=False),
        Column("rating_sum", Numeric(12, 1), nullable=False),
        Column("location", GeographicPoint(), nullable=False),
        CheckConstraint("rating_count >= 0", name="users_rating_count_positive"),
    )

    ratings: ClassVar[Table] = Table(
        "ratings",
        MySQLConnection.metadata,
        Column("user_id", ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True),
        Column("movie_id", ForeignKey("movies.movie_id", ondelete="RESTRICT"), primary_key=True),
        Column("rating", Numeric(2, 1), nullable=False),
        Column("rated_at", DateTime, nullable=False),
        CheckConstraint(
            "rating BETWEEN 0.5 AND 5 AND MOD(rating * 2, 1) = 0", name="ratings_half_steps"
        ),
    )
