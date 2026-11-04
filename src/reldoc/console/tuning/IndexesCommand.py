from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class IndexesCommand(CommandBase):
    name = "indexes"
    help = "leaves exactly these index groups in place"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--groups", type=int, nargs="*", default=[], metavar="N")

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings) as workbench:
            for kit in workbench.kits:
                manager = kit.index_manager()
                seconds = manager.set_groups(args.groups)
                manager.refresh_statistics()
                sys.stdout.write(
                    f"{kit.target:<6} {seconds:7.2f} s  "
                    f"{manager.size_bytes() / 1e6:8.1f} MB in indexes  "
                    f"{sorted(manager.current())}\n"
                )
        return 0
