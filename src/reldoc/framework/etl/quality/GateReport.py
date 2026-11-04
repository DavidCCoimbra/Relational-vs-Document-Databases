from __future__ import annotations

from dataclasses import dataclass, field

from reldoc.framework.etl.quality.CheckResultDto import CheckResultDto
from reldoc.framework.etl.quality.Severity import Severity


@dataclass(frozen=True, slots=True)
class GateReport:
    gate: str
    results: list[CheckResultDto] = field(default_factory=list[CheckResultDto])

    @property
    def failures(self) -> list[CheckResultDto]:
        return [r for r in self.results if not r.passed and r.severity is Severity.ERROR]

    @property
    def warnings(self) -> list[CheckResultDto]:
        return [r for r in self.results if not r.passed and r.severity is Severity.WARNING]

    @property
    def passed(self) -> bool:
        return not self.failures
