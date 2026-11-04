from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING

from reldoc.benchmark.answers.dtos.AnswerDto import AnswerDto
from reldoc.benchmark.answers.PlainValue import PlainValue
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.framework.core.config.enums.Target import Target
from reldoc.tuning.plans.PlanInputsFinder import PlanInputsFinder
from reldoc.tuning.plans.PlannedOperations import PlannedOperations

if TYPE_CHECKING:
    from pathlib import Path

    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto
    from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto


class QueryAnswers:
    def __init__(
        self,
        workbench: Workbench,
        *,
        improvements: StoreImprovementsDto | None = None,
        inputs: PlanInputsDto | None = None,
    ) -> None:
        self._workbench = workbench
        self._improvements = improvements
        self._inputs = inputs

    def run(self) -> tuple[PlanInputsDto, list[AnswerDto], Path]:
        inputs = self._inputs or PlanInputsFinder.busiest(self._workbench.settings)
        calls = {
            kit.target: PlannedOperations.of(kit.store(self._improvements), inputs)
            for kit in self._workbench.kits
        }
        report = MeasurementReport(
            self._workbench,
            "answers",
            inputs=asdict(inputs),
            improvements=asdict(self._improvements) if self._improvements else None,
        )
        with report:
            answers = [
                AnswerDto(
                    operation,
                    PlainValue.of(calls[Target.MYSQL][operation]()),
                    PlainValue.of(calls[Target.MONGO][operation]()),
                )
                for operation in calls[Target.MYSQL]
            ]
            report.body["answers"] = [{**asdict(answer), "same": answer.same} for answer in answers]
            report.body["all_same"] = all(answer.same for answer in answers)
        return inputs, answers, report.path
