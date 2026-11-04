from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.concurrency.SettleMeasurement import SettleMeasurement
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class SettleCommand(CommandBase):
    name = "settle"
    help = "runs the mixed workload on both databases for a while after a load, not counted"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--minutes", type=float, default=SettleMeasurement.MINUTES)
        parser.add_argument("--clients", type=int, default=SettleMeasurement.CLIENTS)
        parser.add_argument(
            "--optimized", action="store_true", help="use the improvements, as the final design"
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings, min_pool_size=args.clients) as workbench:
            outcome = SettleMeasurement(
                workbench,
                minutes=args.minutes,
                clients=args.clients,
                improvements=StoreImprovementsDto.all() if args.optimized else None,
            ).run()
        for item in outcome.rounds:
            sys.stdout.write(
                f"{item.target:<6}{item.choice:<8}{item.operations_per_s:>9.1f} ops/s\n"
            )
        sys.stdout.write(f"report at {outcome.report_path}\n")
        return 0
