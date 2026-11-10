from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.benchmark.storage.StorageMeasurement import StorageMeasurement
from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class StorageCommand(CommandBase):
    name = "storage"
    help = "saves how much space data and indexes take"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--label", default="current", help="names the file, like baseline")

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings) as workbench:
            outcome = StorageMeasurement(workbench, label=args.label).run()
        for target, size in outcome.sizes.items():
            sys.stdout.write(
                f"{target:<6} data {size['data_bytes'] / self.BYTES_PER_MB:8.1f} MB  "
                f"indexes {size['index_bytes'] / self.BYTES_PER_MB:8.1f} MB\n"
            )
        sys.stdout.write(f"report at {outcome.report_path}\n")
        return 0
