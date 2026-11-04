from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.framework.etl.quality.QualityCheckBase import QualityCheckBase
from reldoc.framework.etl.quality.Severity import Severity

if TYPE_CHECKING:
    import pandas as pd

    from reldoc.framework.etl.contracts.TableSet import TableSet


class RowCountCheck(QualityCheckBase):
    def __init__(self, table: str, expected: int, *, severity: Severity = Severity.ERROR) -> None:
        super().__init__(table, severity=severity)
        self.expected = expected

    @property
    @override
    def name(self) -> str:
        return f"row_count({self.table}={self.expected})"

    @override
    def evaluate(self, df: pd.DataFrame, tables: TableSet) -> tuple[bool, str]:
        return len(df) == self.expected, f"rows: {len(df)}, expected {self.expected}"
