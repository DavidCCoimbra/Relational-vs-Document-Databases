from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from datetime import datetime

    from reldoc.ingestion.verify.dtos.VerifyCheckDto import VerifyCheckDto


@dataclass(frozen=True, slots=True)
class VerifyReportDto:
    checked_at: datetime
    seed: int
    checks: list[VerifyCheckDto]

    @property
    def passed(self) -> bool:
        return all(check.passed for check in self.checks)

    def record(self) -> dict[str, Any]:
        return {**asdict(self), "passed": self.passed}
