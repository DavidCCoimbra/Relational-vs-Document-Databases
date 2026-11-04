from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.tuning.indexes.IndexGroupId import IndexGroupId
    from reldoc.tuning.indexes.MongoIndexDto import MongoIndexDto
    from reldoc.tuning.indexes.MySQLIndexDto import MySQLIndexDto


@dataclass(frozen=True, slots=True)
class IndexGroupDto:
    number: IndexGroupId
    title: str
    mysql: tuple[MySQLIndexDto, ...]
    mongo: tuple[MongoIndexDto, ...]
