from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.benchmark.states.IndexStateChange import IndexStateChange
from reldoc.benchmark.states.StateMeasurement import StateMeasurement
from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.measure.StateBenchCommandBase import StateBenchCommandBase

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog


class BenchIndexesCommand(StateBenchCommandBase):
    name = "bench-indexes"
    help = "measures each index group, adding them one at a time"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--groups",
            type=int,
            nargs="+",
            default=[group.number for group in IndexCatalog.GROUPS],
            metavar="N",
        )
        super().configure(parser)
        parser.add_argument(
            "--build-repeats", type=int, default=3, help="times each group is built from nothing"
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings, min_pool_size=max(args.clients)) as workbench:
            change = IndexStateChange(workbench, args.groups, build_repeats=args.build_repeats)
            outcome = StateMeasurement(workbench, change, self._run_plan(args)).run()
            return self._print_states(outcome)
