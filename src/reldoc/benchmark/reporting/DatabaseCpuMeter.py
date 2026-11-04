from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, ClassVar

from sqlalchemy import text

from reldoc.framework.core.config.Target import Target

if TYPE_CHECKING:
    from collections.abc import Callable

    from reldoc.bootstrap.Workbench import Workbench

type CpuMeter = Callable[[], int | None]


class DatabaseCpuMeter:
    CGROUPS: ClassVar[Path] = Path("/host/cgroup")

    @classmethod
    def for_target(cls, workbench: Workbench, target: Target) -> CpuMeter:
        hostname = cls.hostname(workbench, target)
        return lambda: cls.container_usec(hostname)

    @staticmethod
    def hostname(workbench: Workbench, target: Target) -> str:
        if target is Target.MYSQL:
            with workbench.mysql.engine.connect() as connection:
                return str(connection.execute(text("SELECT @@hostname")).scalar_one())
        return str(workbench.mongo.client.admin.command("serverStatus")["host"]).partition(":")[0]

    @classmethod
    def container_usec(cls, hostname: str) -> int | None:
        for scope in cls.CGROUPS.glob(f"docker-{hostname}*.scope"):
            for line in (scope / "cpu.stat").read_text(encoding="utf-8").splitlines():
                name, _, value = line.partition(" ")
                if name == "usage_usec":
                    return int(value)
        return None

    @staticmethod
    def unknown() -> int | None:
        return None
