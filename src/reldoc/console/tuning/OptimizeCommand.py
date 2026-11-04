from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.metrics.PrometheusSnapshot import PrometheusSnapshot

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class OptimizeCommand(CommandBase):
    name = "optimize"
    help = "applies the final physical design, or removes it"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--off", action="store_true", help="back to the baseline")

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings) as workbench:
            workbench.set_optimized(on=not args.off)
            for kit in workbench.kits:
                manager = kit.index_manager()
                manager.refresh_statistics()
                sys.stdout.write(
                    f"{kit.target:<6} {manager.size_bytes() / 1e6:8.1f} MB in indexes  "
                    f"{sorted(manager.current())}\n"
                )
            if settings.app.monitoring:
                PrometheusSnapshot.indexes(workbench)
        return 0
