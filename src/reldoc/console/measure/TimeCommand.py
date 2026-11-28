from __future__ import annotations

import sys
from typing import TYPE_CHECKING, ClassVar, override

from reldoc.benchmark.timing.QueryTimingMeasurement import QueryTimingMeasurement
from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.framework.core.config.enums.Target import Target

if TYPE_CHECKING:
    import argparse
    from collections.abc import Iterable

    from reldoc.benchmark.timing.dtos.TimingSummaryDto import TimingSummaryDto
    from reldoc.framework.core.config.Settings import Settings


class TimeCommand(CommandBase):
    name = "time"
    help = "times each query and write, one call at a time, in both databases"
    COLUMN_WIDTH: ClassVar[int] = 24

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
            "--label",
            default="",
            help="names a timing kept out of the before and after tables",
        )
        parser.add_argument(
            "--only",
            nargs="+",
            default=[],
            metavar="OP",
            help="times only these operations, e.g. --only W5",
        )
        parser.add_argument(
            "--detailed",
            action="store_true",
            help="also keep each call, with the database's CPU and the rows returned",
        )

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings) as workbench:
            outcome = QueryTimingMeasurement(
                workbench,
                runs=args.runs,
                warmup=args.warmup,
                improvements=self._improvements(args),
                detailed=args.detailed,
                label=args.label,
                only=frozenset(args.only),
            ).run()
        self._print_table(self._by_operation(outcome.summaries))
        sys.stdout.write(f"median and p95 in ms, n={args.runs}; report at {outcome.report_path}\n")
        return 0

    @staticmethod
    def _by_operation(
        summaries: Iterable[TimingSummaryDto],
    ) -> dict[str, dict[Target, TimingSummaryDto]]:
        by_operation: dict[str, dict[Target, TimingSummaryDto]] = {}
        for summary in summaries:
            by_operation.setdefault(summary.operation, {})[summary.target] = summary
        return by_operation

    @classmethod
    def _print_table(cls, by_operation: dict[str, dict[Target, TimingSummaryDto]]) -> None:
        header = "".join(f"{target.label:>{cls.COLUMN_WIDTH}}" for target in Target.all())
        sys.stdout.write(f"{'':<4}{header}\n")
        for operation, row in by_operation.items():
            cells = "".join(cls._cell(row.get(target)) for target in Target.all())
            sys.stdout.write(f"{operation:<4}{cells}\n")

    @staticmethod
    def _cell(summary: TimingSummaryDto | None) -> str:
        if summary is None:
            return f"{'-':>{TimeCommand.COLUMN_WIDTH}}"
        cpu = "" if summary.database_cpu_ms is None else f" cpu {summary.database_cpu_ms:.1f}"
        return f"{summary.p50_ms:>10.2f} / {summary.p95_ms:<8.2f}{cpu}".rjust(
            TimeCommand.COLUMN_WIDTH
        )
