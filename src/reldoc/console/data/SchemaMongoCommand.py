from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.ingestion.mongo.MongoSchema import MongoSchema

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class SchemaMongoCommand(CommandBase):
    name = "schema-mongo"
    help = "prints the MongoDB collections and their validators as a mongosh script"

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        sys.stdout.write(MongoSchema.create_js())
        return 0
