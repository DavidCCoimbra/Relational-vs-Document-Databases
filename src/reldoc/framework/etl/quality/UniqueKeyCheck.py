from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.framework.etl.quality.abstracts.QualityCheckBase import QualityCheckBase

if TYPE_CHECKING:
    from collections.abc import Sequence

    import pandas as pd

    from reldoc.framework.etl.contracts.TableSet import TableSet


class UniqueKeyCheck(QualityCheckBase):
    def __init__(self, table: str, columns: Sequence[str]) -> None:
        super().__init__(table)
        self.columns = list(columns)

    @property
    @override
    def name(self) -> str:
        return f"unique({self.table}[{', '.join(self.columns)}])"

    @override
    def evaluate(self, df: pd.DataFrame, tables: TableSet) -> tuple[bool, str]:
        duplicates = int(df.duplicated(subset=self.columns).sum())
        return duplicates == 0, f"duplicates: {duplicates}"
