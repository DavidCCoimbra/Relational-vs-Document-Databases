from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, override

from reldoc.benchmark.answers.AnswersMarkdown import AnswersMarkdown
from reldoc.benchmark.answers.QueryAnswers import QueryAnswers
from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.metrics.PrometheusSnapshot import PrometheusSnapshot
from reldoc.framework.core.files.RecordName import RecordName
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class AnswersCommand(CommandBase):
    name = "answers"
    help = "runs each query once in both databases and compares their answers"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--optimized", action="store_true", help="use the improvements; run `optimize` first"
        )
        parser.add_argument(
            "--out", type=Path, help="the Markdown file; by default in data/results"
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        improvements = StoreImprovementsDto.all() if args.optimized else None
        with Workbench(settings) as workbench:
            inputs, answers, report = QueryAnswers(workbench, improvements=improvements).run()
        if settings.app.monitoring:
            state = "optimized" if args.optimized else "baseline"
            PrometheusSnapshot.answers(settings.app.pushgateway, answers, state=state)
        path: Path = args.out or settings.app.results_dir / f"{RecordName.of('answers')}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(AnswersMarkdown.of(inputs, answers), encoding="utf-8")
        for answer in answers:
            sys.stdout.write(f"{'OK' if answer.same else 'DIFF':<5}{answer.operation}\n")
        sys.stdout.write(f"answers at {path}; report at {report}\n")
        return 0 if all(answer.same for answer in answers) else 1
