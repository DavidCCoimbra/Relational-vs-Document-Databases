from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.framework.infrastructure.health.HealthCheckRunner import HealthCheckRunner

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class DoctorCommand(CommandBase):
    name = "doctor"
    help = "checks MySQL and MongoDB (replica set)"

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        statuses = HealthCheckRunner(settings).run()
        for status in statuses:
            mark = "OK" if status.healthy else "FAIL"
            sys.stdout.write(
                f"{mark:<5}{status.service:<7}{status.latency_ms:>9.1f} ms  {status.detail}\n"
            )
        return 0 if all(status.healthy for status in statuses) else 1
