from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from sqlalchemy import TextClause


@dataclass(frozen=True, slots=True)
class SqlStatementDto:
    sql: TextClause
    params: dict[str, Any] = field(default_factory=dict[str, Any])
