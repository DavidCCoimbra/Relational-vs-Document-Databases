from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MySQLIndexDto:
    name: str
    table: str
    columns: str
    kind: str = "INDEX"
