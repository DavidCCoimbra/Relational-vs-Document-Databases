from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reldoc.tuning.indexes.dtos.MongoIndexDto import MongoIndexDto
    from reldoc.tuning.indexes.dtos.MySQLIndexDto import MySQLIndexDto
    from reldoc.tuning.indexes.enums.IndexGroupId import IndexGroupId


@dataclass(frozen=True, slots=True)
class IndexGroupDto:
    number: IndexGroupId
    title: str
    mysql: tuple[MySQLIndexDto, ...]
    mongo: tuple[MongoIndexDto, ...]
