from __future__ import annotations

import sys
from typing import TYPE_CHECKING, ClassVar, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.batches.BatchSizeMeasurement import BatchSizeMeasurement

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class BenchBatchesCommand(CommandBase):
    name = "bench-batches"
    help = "measures the load time of each batch size, one worker, both databases interleaved"

    BATCH_SIZES: ClassVar[tuple[int, ...]] = (250, 500, 1_000, 2_500, 5_000, 10_000, 25_000, 50_000)
    ROUNDS: ClassVar[int] = 30
    PAUSE_S: ClassVar[float] = 2.0

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--batch-sizes", type=int, nargs="+", default=list(self.BATCH_SIZES), metavar="N"
        )
        parser.add_argument("--rounds", type=int, default=self.ROUNDS, help="loads per size")
        parser.add_argument(
            "--pause", type=float, default=self.PAUSE_S, help="seconds before each load"
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings) as workbench:
            outcome = BatchSizeMeasurement(
                workbench, batch_sizes=args.batch_sizes, rounds=args.rounds, pause_s=args.pause
            ).run()
        for target, by_size in outcome.medians_s.items():
            sizes = "  ".join(f"{size}: {seconds:.1f}s" for size, seconds in by_size.items())
            sys.stdout.write(f"{target:<6} {sizes}  best {outcome.best[target]}\n")
        sys.stdout.write(f"report at {outcome.report_path}\n")
        return 0
