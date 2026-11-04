from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.framework.etl.quality.abstracts.QualityCheckBase import QualityCheckBase

if TYPE_CHECKING:
    import pandas as pd

    from reldoc.framework.etl.contracts.TableSet import TableSet


class NotEmptyCheck(QualityCheckBase):
    @property
    @override
    def name(self) -> str:
        return f"not_empty({self.table})"

    @override
    def evaluate(self, df: pd.DataFrame, tables: TableSet) -> tuple[bool, str]:
        return len(df) > 0, f"rows: {len(df)}"
