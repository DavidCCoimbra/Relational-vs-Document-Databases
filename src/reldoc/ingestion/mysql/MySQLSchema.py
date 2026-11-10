from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from sqlalchemy.dialects import mysql
from sqlalchemy.schema import CreateTable

from reldoc.catalog.mysql.CatalogTables import CatalogTables
from reldoc.credits.mysql.CreditsTables import CreditsTables
from reldoc.framework.infrastructure.connections.MySQLConnection import MySQLConnection
from reldoc.ratings.mysql.RatingsTables import RatingsTables

if TYPE_CHECKING:
    from sqlalchemy import MetaData, Table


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
