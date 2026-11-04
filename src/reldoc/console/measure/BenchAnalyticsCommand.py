from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.benchmark.analytics.AnalyticsMeasurement import AnalyticsMeasurement
from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.CommandBase import CommandBase
from reldoc.workload.improvements.StoreImprovements import StoreImprovements

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class BenchAnalyticsCommand(CommandBase):
    name = "bench-analytics"
    help = "measures the analytical queries alone, outside the mixed workload"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--runs", type=int, default=AnalyticsMeasurement.RUNS, help="measured calls"
        )
        parser.add_argument(
            "--warmup", type=int, default=AnalyticsMeasurement.WARMUP, help="not counted"
        )
        parser.add_argument(
            "--optimized", action="store_true", help="use the improvements, as the final design"
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings) as workbench:
            outcome = AnalyticsMeasurement(
                workbench,
                runs=args.runs,
                warmup=args.warmup,
                improvements=StoreImprovements.all() if args.optimized else None,
            ).run()
        for item in outcome.summaries:
            sys.stdout.write(
                f"{item.target:<6} R4 p50 {item.p50_ms:8.1f} ms  p95 {item.p95_ms:8.1f}  "
                f"p99 {item.p99_ms:8.1f}  [{item.min_ms:7.1f}-{item.max_ms:7.1f}]  "
                f"database cpu {self._cpu_ms(item.database_cpu_ms)} per call  n={item.runs}\n"
            )
        sys.stdout.write(f"report at {outcome.report_path}\n")
        return 0

    @staticmethod
    def _cpu_ms(value: float | None) -> str:
        return "unknown" if value is None else f"{value:7.1f} ms"
