from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.framework.etl.quality.abstracts.QualityCheckBase import QualityCheckBase

if TYPE_CHECKING:
    from collections.abc import Sequence

    import pandas as pd

    from reldoc.framework.etl.contracts.TableSet import TableSet


class NotNullCheck(QualityCheckBase):
    def __init__(self, table: str, columns: Sequence[str]) -> None:
        super().__init__(table)
        self.columns = list(columns)

    @property
    @override
    def name(self) -> str:
        return f"not_null({self.table}[{', '.join(self.columns)}])"

    @override
    def evaluate(self, df: pd.DataFrame, tables: TableSet) -> tuple[bool, str]:
        nulls = {col: int(df[col].isna().sum()) for col in self.columns}
        offending = {col: n for col, n in nulls.items() if n}
        return not offending, f"nulls: {offending}" if offending else "no nulls"
