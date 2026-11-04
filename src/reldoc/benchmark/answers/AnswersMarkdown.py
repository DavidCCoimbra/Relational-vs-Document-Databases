from __future__ import annotations

import json
from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from reldoc.benchmark.summary.MarkdownTable import MarkdownTable
from reldoc.framework.core.config.enums.Target import Target

if TYPE_CHECKING:
    from reldoc.benchmark.answers.dtos.AnswerDto import AnswerDto
    from reldoc.tuning.plans.dtos.PlanInputsDto import PlanInputsDto


class AnswersMarkdown:
    @classmethod
    def of(cls, inputs: PlanInputsDto, answers: list[AnswerDto]) -> str:
        same = sum(answer.same for answer in answers)
        overview = MarkdownTable.of(
            ["Query", "Answers"],
            [[answer.operation, "same" if answer.same else "DIFFERENT"] for answer in answers],
        )
        sections = [cls._section(answer) for answer in answers]
        return (
            f"# Answers of each query\n\nInputs: `{json.dumps(asdict(inputs), default=str)}`.\n\n"
            f"{same} of {len(answers)} queries give the same answer in both databases.\n\n"
            f"{overview}\n\n" + "\n\n".join(sections) + "\n"
        )

    @classmethod
    def _section(cls, answer: AnswerDto) -> str:
        if answer.same:
            return f"## {answer.operation}: same in both\n\n{cls._value(answer.mysql)}"
        return (
            f"## {answer.operation}: DIFFERENT\n\n### {Target.MYSQL.label}\n\n"
            f"{cls._value(answer.mysql)}\n\n### {Target.MONGO.label}\n\n{cls._value(answer.mongo)}"
        )

    @staticmethod
    def _value(value: Any) -> str:  # noqa: ANN401 - a plain query result
        flat_rows = (
            isinstance(value, list)
            and value
            and all(isinstance(row, dict) for row in value)
            and all(not isinstance(cell, dict | list) for row in value for cell in row.values())
        )
        if flat_rows:
            header = list(value[0])
            rows = [[str(row.get(column, "")) for column in header] for row in value]
            return MarkdownTable.of(header, rows)
        return f"```json\n{json.dumps(value, indent=2, ensure_ascii=False)}\n```"
