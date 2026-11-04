from __future__ import annotations

import sys
from typing import TYPE_CHECKING, override

from reldoc.console.abstracts.CommandBase import CommandBase
from reldoc.extras.framework.core.config.RedisSettings import RedisSettings
from reldoc.extras.framework.infrastructure.connections.RedisConnection import RedisConnection
from reldoc.extras.framework.infrastructure.health.RedisHealthCheck import RedisHealthCheck
from reldoc.framework.infrastructure.health.HealthCheckRunner import HealthCheckRunner

if TYPE_CHECKING:
    import argparse

    from reldoc.framework.core.config.Settings import Settings


class DoctorCommand(CommandBase):
    name = "doctor"
    help = "checks MySQL and MongoDB (replica set); --redis also checks the extra cache"

    @override
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--redis", action="store_true", help="also check Redis (an extra)")

    @override
    def run(self, settings: Settings, args: argparse.Namespace) -> int:
        statuses = HealthCheckRunner(settings).run()
        if args.redis:
            with RedisConnection(RedisSettings()) as client:
                statuses.append(RedisHealthCheck(client).run())
        for status in statuses:
            mark = "OK" if status.healthy else "FAIL"
            sys.stdout.write(
                f"{mark:<5}{status.service:<7}{status.latency_ms:>9.1f} ms  {status.detail}\n"
            )
        return 0 if all(status.healthy for status in statuses) else 1
