from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from reldoc.framework.etl.quality.CheckResultDto import CheckResultDto
from reldoc.framework.etl.quality.Severity import Severity

if TYPE_CHECKING:
    import pandas as pd

    from reldoc.framework.etl.contracts.TableSet import TableSet


class QualityCheckBase(ABC):
    def __init__(self, table: str, *, severity: Severity = Severity.ERROR) -> None:
        self.table = table
        self.severity = severity

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def evaluate(self, df: pd.DataFrame, tables: TableSet) -> tuple[bool, str]:
        """Returns (passed, detail). `tables` is for the checks that cross tables."""

    def check(self, tables: TableSet) -> CheckResultDto:
        df = tables.get(self.table)
        if df is None:
            return CheckResultDto(
                self.name, passed=False, detail="table missing", severity=self.severity
            )
        try:
            passed, detail = self.evaluate(df, tables)
        except KeyError as exc:
            passed, detail = False, f"column missing: {exc}"
        return CheckResultDto(self.name, passed=passed, detail=detail, severity=self.severity)
