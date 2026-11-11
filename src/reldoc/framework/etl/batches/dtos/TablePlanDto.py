from __future__ import annotations

from dataclasses import dataclass
from typing import Any

type Row = dict[str, Any]


@dataclass(frozen=True, slots=True)
class TablePlanDto:
    name: str
    rows: list[Row]
