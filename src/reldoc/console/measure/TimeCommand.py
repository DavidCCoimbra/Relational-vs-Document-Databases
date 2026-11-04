from __future__ import annotations

import contextlib
import sys
from typing import TYPE_CHECKING, override

from reldoc.benchmark.timing.QueryTimingMeasurement import QueryTimingMeasurement
from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.metrics.PrometheusRunObserver import PrometheusRunObserver
from reldoc.extras.benchmark.metrics.PrometheusSnapshot import PrometheusSnapshot
from reldoc.framework.core.config.enums.Target import Target
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

if TYPE_CHECKING:
    import argparse

    from reldoc.benchmark.timing.dtos.TimingSummaryDto import TimingSummaryDto
    from reldoc.framework.core.config.Settings import Settings


class TimeCommand(CommandBase):
    name = "time"
    help = "times each query and write, one call at a time, in both databases"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--runs", type=int, default=QueryTimingMeasurement.RUNS, help="measured calls"
        )
        parser.add_argument(
            "--warmup", type=int, default=QueryTimingMeasurement.WARMUP, help="not counted"
        )
        parser.add_argument(
            "--optimized", action="store_true", help="use the improvements; run `optimize` first"
        )
        parser.add_argument(
            "--detailed",
            action="store_true",
            help="also keep each call, with the database's CPU and the rows returned",
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        state = "optimized" if args.optimized else "baseline"
        monitoring = settings.app.monitoring
        observer = (
            PrometheusRunObserver.pushing(settings.app.pushgateway, state=state)
            if monitoring
            else None
        )
        with Workbench(settings) as workbench, observer or contextlib.nullcontext():
            if monitoring:
                PrometheusSnapshot.indexes(workbench)
            outcome = QueryTimingMeasurement(
                workbench,
                runs=args.runs,
                warmup=args.warmup,
                improvements=StoreImprovementsDto.all() if args.optimized else None,
                detailed=args.detailed,
                observer=observer,
            ).run()
        by_operation: dict[str, dict[Target, TimingSummaryDto]] = {}
        for summary in outcome.summaries:
            by_operation.setdefault(summary.operation, {})[summary.target] = summary
        header = "".join(f"{target.label:>24}" for target in Target.all())
        sys.stdout.write(f"{'':<4}{header}\n")
        for operation, row in by_operation.items():
            cells = "".join(self._cell(row.get(target)) for target in Target.all())
            sys.stdout.write(f"{operation:<4}{cells}\n")
        sys.stdout.write(f"median and p95 in ms, n={args.runs}; report at {outcome.report_path}\n")
        return 0

    @staticmethod
    def _cell(summary: TimingSummaryDto | None) -> str:
        if summary is None:
            return f"{'-':>24}"
        cpu = "" if summary.database_cpu_ms is None else f" cpu {summary.database_cpu_ms:.1f}"
        return f"{summary.p50_ms:>10.2f} / {summary.p95_ms:<8.2f}{cpu}".rjust(24)
