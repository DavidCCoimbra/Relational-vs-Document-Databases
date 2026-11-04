from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.framework.etl.quality.QualityCheckBase import QualityCheckBase
from reldoc.framework.etl.quality.Severity import Severity

if TYPE_CHECKING:
    import pandas as pd

    from reldoc.framework.etl.contracts.TableSet import TableSet


class ReferentialIntegrityCheck(QualityCheckBase):
    """All the keys in `table.column` exist in `parent.parent_column` (no orphans)."""

    def __init__(
        self,
        table: str,
        column: str,
        parent: str,
        parent_column: str,
        *,
        severity: Severity = Severity.ERROR,
    ) -> None:
        super().__init__(table, severity=severity)
        self.column = column
        self.parent = parent
        self.parent_column = parent_column

    @property
    @override
    def name(self) -> str:
        return f"fk({self.table}.{self.column} -> {self.parent}.{self.parent_column})"

    @override
    def evaluate(self, df: pd.DataFrame, tables: TableSet) -> tuple[bool, str]:
        parent = tables.get(self.parent)
        if parent is None:
            return False, "parent table missing"
        keys = df[self.column].dropna()
        orphans = int((~keys.isin(parent[self.parent_column])).sum())
        return orphans == 0, f"orphans: {orphans}"
