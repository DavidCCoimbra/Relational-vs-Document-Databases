from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.ingestion.mysql.MySQLSchema import MySQLSchema

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class SchemaSqlCommand(CommandBase):
    name = "schema-sql"
    help = "prints the MySQL schema as a SQL script"

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        sys.stdout.write(MySQLSchema.create_sql())
        return 0
