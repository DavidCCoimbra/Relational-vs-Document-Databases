from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.indexes.IndexBuildMeasurement import IndexBuildMeasurement
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class IndexBuildsCommand(CommandBase):
    name = "bench-index-builds"
    help = "measures how long each index group takes to build, from nothing"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--groups",
            type=int,
            nargs="+",
            default=[group.number for group in IndexCatalog.GROUPS],
            metavar="N",
        )
        parser.add_argument("--repeats", type=int, default=3, help="builds per group")

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings) as workbench:
            outcome = IndexBuildMeasurement(workbench, args.groups, repeats=args.repeats).run()
        for target, groups in outcome.seconds_by_target.items():
            for group, seconds in groups.items():
                sys.stdout.write(f"{target:<6} group {group}  {seconds:8.2f} s\n")
        sys.stdout.write(f"report at {outcome.report_path}\n")
        return 0
