from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from collections.abc import Callable

    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.framework.core.config.enums.Target import Target

type CpuMeter = Callable[[], int | None]


class DatabaseCpuMeter:
    CGROUPS: ClassVar[Path] = Path("/host/cgroup")

    @classmethod
    def for_target(cls, workbench: Workbench, target: Target) -> CpuMeter:
        hostname = workbench.kit(target).hostname()
        return lambda: cls.container_usec(hostname)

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

    @staticmethod
    def difference(before: int | None, after: int | None) -> int | None:
        return None if before is None or after is None else after - before
