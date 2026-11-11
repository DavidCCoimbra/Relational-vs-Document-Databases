from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pymongo.database import Database
    from sqlalchemy.engine import Engine

    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument


@dataclass(frozen=True, slots=True)
class DatabasesDto:
    mysql: Engine
    mongo: Database[MongoDocument]
