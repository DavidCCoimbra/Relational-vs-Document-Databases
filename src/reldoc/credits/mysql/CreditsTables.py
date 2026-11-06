from __future__ import annotations

from typing import ClassVar

from sqlalchemy import CHAR, Column, ForeignKey, Integer, SmallInteger, String, Table

from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection


class CreditsTables:
    """The credits tables in MySQL, registered in the shared metadata."""

    people: ClassVar[Table] = Table(
        "people",
        MySQLConnection.metadata,
        Column("person_id", Integer, primary_key=True, autoincrement=False),
        Column("name", String(255), nullable=False),
        Column("gender", SmallInteger),
    )

    cast_credits: ClassVar[Table] = Table(
        "cast_credits",
        MySQLConnection.metadata,
        Column("credit_id", CHAR(24), primary_key=True),
        Column(
            "movie_id",
            ForeignKey("movies.movie_id", ondelete="RESTRICT"),
            nullable=False,
            index=True,
        ),
        Column("person_id", ForeignKey("people.person_id", ondelete="RESTRICT"), nullable=False),
        Column("character_name", String(512), nullable=False),
        Column("cast_order", Integer, nullable=False),
    )

    crew_credits: ClassVar[Table] = Table(
        "crew_credits",
        MySQLConnection.metadata,
        Column("credit_id", CHAR(24), primary_key=True),
        Column(
            "movie_id",
            ForeignKey("movies.movie_id", ondelete="RESTRICT"),
            nullable=False,
            index=True,
        ),
        Column("person_id", ForeignKey("people.person_id", ondelete="RESTRICT"), nullable=False),
        Column("department", String(64), nullable=False),
        Column("job", String(128), nullable=False),
    )
