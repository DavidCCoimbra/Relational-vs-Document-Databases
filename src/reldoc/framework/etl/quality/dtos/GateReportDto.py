from __future__ import annotations

from dataclasses import dataclass, field

from reldoc.framework.etl.quality.dtos.CheckResultDto import CheckResultDto


@dataclass(frozen=True, slots=True)
class GateReportDto:
    gate: str
    results: list[CheckResultDto] = field(default_factory=list[CheckResultDto])

    @property
    def failures(self) -> list[CheckResultDto]:
        return [r for r in self.results if not r.passed]

    @property
    def passed(self) -> bool:
        return not self.failures
