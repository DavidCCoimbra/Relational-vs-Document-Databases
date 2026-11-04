from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from sqlalchemy import ForeignKeyConstraint
from sqlalchemy.dialects import mysql
from sqlalchemy.schema import AddConstraint, CreateTable

from reldoc.catalog.mysql.CatalogTables import CatalogTables
from reldoc.credits.mysql.CreditsTables import CreditsTables
from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection
from reldoc.ratings.mysql.RatingsTables import RatingsTables

if TYPE_CHECKING:
    from sqlalchemy import MetaData, Table
    from sqlalchemy.engine import Dialect


class MySQLSchema:
    DOMAINS: ClassVar[tuple[type, ...]] = (CatalogTables, CreditsTables, RatingsTables)
    metadata: ClassVar[MetaData] = MySQLConnection.metadata

    @classmethod
    def table(cls, name: str) -> Table:
        return cls.metadata.tables[name]

    @classmethod
    def tables(cls) -> list[Table]:
        return list(cls.metadata.sorted_tables)

    @classmethod
    def create_sql(cls) -> str:
        dialect = mysql.dialect()
        statements = [
            str(CreateTable(table).compile(dialect=dialect)).strip() + ";" for table in cls.tables()
        ]
        header = "-- Generated from the tables in the code. Do not edit by hand.\n\n"
        return header + "\n\n".join(statements) + "\n"

    @classmethod
    def foreign_key_statements(cls, dialect: Dialect) -> list[str]:
        """One `ALTER TABLE` per table with all its keys: with the checks on, MySQL copies the
        table to validate them, so one statement per key would copy it once per key.

        `isolate_from_table=False` keeps the shared metadata intact: by default `AddConstraint`
        removes the key from every later `CREATE TABLE` in the same process."""
        statements = []
        for table in cls.tables():
            prefix = f"ALTER TABLE {dialect.identifier_preparer.format_table(table)} "
            clauses = [
                str(
                    AddConstraint(constraint, isolate_from_table=False).compile(dialect=dialect)
                ).removeprefix(prefix)
                for constraint in table.constraints
                if isinstance(constraint, ForeignKeyConstraint)
            ]
            if clauses:
                statements.append(prefix + ", ".join(clauses))
        return statements
