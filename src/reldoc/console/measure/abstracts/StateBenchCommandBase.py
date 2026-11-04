from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.benchmark.concurrency.SimulatedClient import SimulatedClient
from reldoc.benchmark.states.dtos.RunPlanDto import RunPlanDto
from reldoc.console.abstracts.CommandBase import CommandBase

if TYPE_CHECKING:
    import argparse

    from reldoc.benchmark.states.dtos.StateOutcomeDto import StateOutcomeDto


class StateBenchCommandBase(CommandBase):
    """Base of the benchmarks that measure the workload in a series of states (indexes,
    improvements): they share the run arguments and the report."""

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--clients", type=int, nargs="+", default=[1, 8], metavar="N")
        parser.add_argument("--blocks", type=int, default=2, help="repetitions; must be even")
        parser.add_argument("--duration", type=float, default=20.0, help="seconds per run")
        parser.add_argument("--warmup", type=float, default=10.0, help="seconds after a change")
        parser.add_argument("--pause", type=float, default=2.0, help="seconds before each run")
        parser.add_argument(
            "--read-share",
            type=float,
            default=SimulatedClient.READ_SHARE,
            help="0 measures only rating writes",
        )
        parser.add_argument(
            "--catalog-writes", type=int, default=200, help="movies added and removed per state"
        )

    @staticmethod
    def _run_plan(args: argparse.Namespace) -> RunPlanDto:
        return RunPlanDto(
            clients=args.clients,
            blocks=args.blocks,
            duration_s=args.duration,
            warmup_s=args.warmup,
            pause_s=args.pause,
            read_share=args.read_share,
            catalog_writes=args.catalog_writes,
        )

    @staticmethod
    def _print_states(outcome: StateOutcomeDto) -> int:
        for row in outcome.summary:
            latencies = "  ".join(f"{kind} {value:.1f}" for kind, value in row.p50_ms.items())
            sys.stdout.write(
                f"{row.state!s:<14}{row.target:<6}{row.clients:>3} clients "
                f"{row.operations_per_s:>8.1f} ops/s  errors {row.errors}  "
                f"mismatches {row.total_mismatches}  {latencies}\n"
            )
        sys.stdout.write(f"report at {outcome.report_path}\n")
        return 0 if outcome.consistent else 1
