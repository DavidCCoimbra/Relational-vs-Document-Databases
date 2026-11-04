from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.benchmark.states.ImprovementStateChange import ImprovementStateChange
from reldoc.benchmark.states.StateMeasurement import StateMeasurement
from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.measure.abstracts.StateBenchCommandBase import StateBenchCommandBase

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class BenchImprovementsCommand(StateBenchCommandBase):
    name = "bench-improvements"
    help = "measures the query and schema improvements"

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings, min_pool_size=max(args.clients)) as workbench:
            change = ImprovementStateChange(workbench)
            outcome = StateMeasurement(workbench, change, self._run_plan(args)).run()
            return self._print_states(outcome)
