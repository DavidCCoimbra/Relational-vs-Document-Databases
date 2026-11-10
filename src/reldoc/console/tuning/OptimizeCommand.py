from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.tuning.indexes.IndexCatalog import IndexCatalog

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class OptimizeCommand(CommandBase):
    name = "optimize"
    help = "applies the final physical design, or removes it"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--off", action="store_true", help="back to the baseline")
        parser.add_argument(
            "--groups",
            type=int,
            nargs="+",
            default=[int(group) for group in IndexCatalog.KEPT],
            metavar="N",
            help="the index groups to apply; by default the kept ones",
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings) as workbench:
            workbench.set_optimized(on=not args.off, groups=args.groups)
            for kit in workbench.kits:
                manager = kit.index_manager()
                manager.refresh_statistics()
                sys.stdout.write(f"{kit.target:<6} {self._index_footprint(manager)}\n")
        return 0
