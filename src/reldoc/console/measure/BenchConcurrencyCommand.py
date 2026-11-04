from __future__ import annotations

import contextlib
import sys
from typing import TYPE_CHECKING, override

from reldoc.benchmark.concurrency.ConcurrencyMeasurement import ConcurrencyMeasurement
from reldoc.benchmark.concurrency.SimulatedClient import SimulatedClient
from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.concurrency.ThreadClientExecution import ThreadClientExecution
from reldoc.extras.benchmark.metrics.PrometheusRunObserver import PrometheusRunObserver
from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class BenchConcurrencyCommand(CommandBase):
    name = "bench-concurrency"
    help = "measures concurrent clients against both databases"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--clients", type=int, nargs="+", default=[1, 2, 4, 8, 16, 32], metavar="N"
        )
        parser.add_argument("--blocks", type=int, default=2, help="repetitions; must be even")
        parser.add_argument("--duration", type=float, default=30.0, help="seconds per run")
        parser.add_argument("--pause", type=float, default=2.0, help="seconds before each run")
        parser.add_argument(
            "--read-share", type=float, default=SimulatedClient.READ_SHARE, help="0 for only writes"
        )
        parser.add_argument(
            "--metrics",
            action="store_true",
            help="report live to Prometheus; not for official results",
        )
        parser.add_argument(
            "--optimized",
            action="store_true",
            help="use the improvements; apply the final design first with `reldoc optimize`",
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        state = "optimized" if args.optimized else "baseline"
        observer = (
            PrometheusRunObserver.pushing(settings.app.pushgateway, state=state)
            if args.metrics
            else None
        )
        execution = ThreadClientExecution() if args.metrics else None
        with (
            Workbench(settings, min_pool_size=max(args.clients)) as workbench,
            observer or contextlib.nullcontext(),
        ):
            outcome = ConcurrencyMeasurement(
                workbench,
                clients=args.clients,
                blocks=args.blocks,
                duration_s=args.duration,
                pause_s=args.pause,
                observer=observer,
                execution=execution,
                improvements=StoreImprovementsDto.all() if args.optimized else None,
                read_share=args.read_share,
            ).run()
        for result in outcome.results:
            if result.measured:
                contention = result.contention
                sys.stdout.write(
                    f"{result.target:<6}{result.clients:>3} clients {result.choice:<8}"
                    f"{result.operations_per_s:>9.1f} ops/s  "
                    f"retried {contention.retried_transactions:>5}  "
                    f"lock waits {contention.lock_waits}  "
                    f"aborted {contention.aborted_transactions}  "
                    f"errors {result.errors:>4}  client cpu {result.client_cpu_share:4.2f}"
                    f"{' (client-bound)' if result.client_bound else ''}  "
                    f"database cpu {self._cores(result.database_cpu_cores)}  "
                    f"mismatches {result.total_mismatches}\n"
                )
        sys.stdout.write(f"report at {outcome.report_path}\n")
        return 0 if all(not result.total_mismatches for result in outcome.results) else 1

    @staticmethod
    def _cores(value: float | None) -> str:
        return "unknown" if value is None else f"{value:4.2f}"
