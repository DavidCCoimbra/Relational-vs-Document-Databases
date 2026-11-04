from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.thresholds.ThresholdMeasurement import ThresholdMeasurement

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class BenchThresholdsCommand(CommandBase):
    name = "bench-thresholds"
    help = "sweeps the thresholds and reports the lowest medians"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--batch-sizes",
            type=int,
            nargs="+",
            default=list(ThresholdMeasurement.BATCH_SCALE),
            metavar="N",
        )
        parser.add_argument("--skip-parse", action="store_true", help="only sweep the batch sizes")

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(
            settings, min_pool_size=max(ThresholdMeasurement.BATCH_WORKER_MODES)
        ) as workbench:
            outcome = ThresholdMeasurement(
                workbench, batch_sizes=args.batch_sizes, skip_parse=args.skip_parse
            ).run()
        for key, value in outcome.report.items():
            if key.startswith(("cutoff", "parse_chunk", "batch_size")):
                sys.stdout.write(f"{key}: {value}\n")
        sys.stdout.write(f"report at {outcome.report_path}\n")
        return 0
