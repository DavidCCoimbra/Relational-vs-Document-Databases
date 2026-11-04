from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.benchmark.ingestion.IngestionMeasurement import IngestionMeasurement
from reldoc.benchmark.ingestion.IngestionSummarizer import IngestionSummarizer
from reldoc.benchmark.ingestion.IngestionTarget import IngestionTarget
from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.CommandBase import CommandBase

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class BenchIngestCommand(CommandBase):
    name = "bench-ingest"
    help = "measures ingestion, with sequential and parallel interleaved"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--modes",
            type=int,
            nargs="*",
            default=[2, 4, 8],
            metavar="N",
            help="parallel worker counts; none for the 1-worker load only",
        )
        parser.add_argument("--blocks", type=int, default=6, help="repetitions; must be even")
        parser.add_argument("--warmup", type=int, default=1, help="runs per mode left out")
        parser.add_argument("--pause", type=float, default=5.0, help="seconds before each load")
        parser.add_argument(
            "--batch-size",
            type=int,
            help="use this batch size in both databases, instead of the best of each",
        )
        parser.add_argument(
            "--mysql-bulk",
            action="store_true",
            help="experiment: only MySQL, sequential, as is and with each bulk-load trick",
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        modes: list[int] = [] if args.mysql_bulk else args.modes
        with Workbench(settings, min_pool_size=max(modes, default=1)) as workbench:
            outcome = IngestionMeasurement(
                workbench,
                targets=(
                    IngestionTarget.bulk_experiment()
                    if args.mysql_bulk
                    else IngestionTarget.databases()
                ),
                modes=modes,
                blocks=args.blocks,
                warmup=args.warmup,
                pause_s=args.pause,
                common_batch_size=args.batch_size,
            ).run()
        for item in IngestionSummarizer.summarize(outcome.report.samples):
            sys.stdout.write(
                f"{item.target:<24}{item.workers:>3} workers  {item.runs:>2} runs  "
                f"min {item.min_s:6.2f}  median {item.median_s:6.2f}  max {item.max_s:6.2f}  "
                f"speedup {item.speedup:5.2f}\n"
            )
        sys.stdout.write(f"report at {outcome.report_path}\n")
        return 0
