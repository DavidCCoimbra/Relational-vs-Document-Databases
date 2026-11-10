from __future__ import annotations

import sys
from typing import TYPE_CHECKING, ClassVar, override

from reldoc.bootstrap.Workbench import Workbench
from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.benchmark.concurrency.LostUpdateMeasurement import LostUpdateMeasurement
from reldoc.workload.model.Ids import MovieId

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class LostUpdateCommand(CommandBase):
    name = "lost-update"
    help = "demonstrates the lost update, in both databases"

    MOVIE: ClassVar[MovieId] = MovieId(862)
    """Toy Story: any movie would do, since its counter is restored afterwards."""
    CLIENTS: ClassVar[int] = 8
    INCREMENTS: ClassVar[int] = 200

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        with Workbench(settings) as workbench:
            for kit in workbench.kits:
                result = LostUpdateMeasurement(
                    kit.store(),
                    self.MOVIE,
                    target=kit.target,
                    clients=self.CLIENTS,
                    increments=self.INCREMENTS,
                ).run()
                sys.stdout.write(
                    f"{kit.target:<6} expected {result.expected}  "
                    f"unsafe lost {result.unsafe_lost}  atomic lost {result.atomic_lost}\n"
                )
        return 0
