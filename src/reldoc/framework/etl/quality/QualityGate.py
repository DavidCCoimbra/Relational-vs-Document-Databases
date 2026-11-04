from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.framework.core.errors.QualityGateError import QualityGateError
from reldoc.framework.etl.quality.dtos.GateReportDto import GateReportDto

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.framework.etl.contracts.TableSet import TableSet
    from reldoc.framework.etl.quality.abstracts.QualityCheckBase import QualityCheckBase


class QualityGate:
    """A gate between pipeline stages."""

    def __init__(self, name: str, checks: Sequence[QualityCheckBase]) -> None:
        self.name = name
        self.checks = list(checks)

    def evaluate(self, tables: TableSet) -> GateReportDto:
        return GateReportDto(self.name, [check.check(tables) for check in self.checks])

    def enforce(self, tables: TableSet) -> GateReportDto:
        """Evaluates and raises `QualityGateError` if any check fails."""
        report = self.evaluate(tables)
        if not report.passed:
            summary = "; ".join(f"{r.check}: {r.detail}" for r in report.failures)
            msg = f"gate '{self.name}' failed: {summary}"
            raise QualityGateError(msg)
        return report
