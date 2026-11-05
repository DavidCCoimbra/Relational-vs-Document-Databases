from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class PlansCommand(CommandBase):
    name = "plans"
    help = "saves the execution plans of R1 to R10"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--label", default="current", help="names the file, like baseline")
        parser.add_argument(
            "--optimized",
            action="store_true",
            help="explain the improved queries",
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        improvements = StoreImprovementsDto.all() if args.optimized else None
        with Workbench(settings) as workbench:
            report = MeasurementReport(
                workbench, f"plans-{args.label}", label=args.label, optimized=args.optimized
            )
            with report:
                report.body.update(workbench.capture_plans(improvements))
        sys.stdout.write(f"report at {report.path}\n")
        return 0
