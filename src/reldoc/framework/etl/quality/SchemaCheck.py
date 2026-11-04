from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.framework.etl.quality.QualityCheckBase import QualityCheckBase
from reldoc.framework.etl.quality.Severity import Severity

if TYPE_CHECKING:
    from collections.abc import Mapping

    import pandas as pd

    from reldoc.framework.etl.contracts.TableSet import TableSet


class SchemaCheck(QualityCheckBase):
    """Exact columns and types of a table."""

    def __init__(
        self, table: str, dtypes: Mapping[str, str], *, severity: Severity = Severity.ERROR
    ) -> None:
        super().__init__(table, severity=severity)
        self.dtypes = dict(dtypes)

    @property
    @override
    def name(self) -> str:
        return f"schema({self.table})"

    @override
    def evaluate(self, df: pd.DataFrame, tables: TableSet) -> tuple[bool, str]:
        actual = {str(col): str(dtype) for col, dtype in df.dtypes.items()}
        problems = {
            col: (self.dtypes.get(col), actual.get(col))
            for col in sorted(self.dtypes.keys() | actual.keys())
            if self.dtypes.get(col) != actual.get(col)
        }
        return not problems, f"differences (expected, got): {problems}" if problems else "equal"
