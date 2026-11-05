from __future__ import annotations

import os
import platform
from pathlib import Path
from typing import Any, ClassVar

from reldoc.framework.core.Project import Project


class EnvironmentSnapshot:
    CPU: ClassVar[Path] = Path("/sys/devices/system/cpu")
    DB_CPUS_VARIABLE: ClassVar[str] = f"{Project.NAME.upper()}_DB_CPUS"
    DB_CPUSET_VARIABLE: ClassVar[str] = f"{Project.NAME.upper()}_DB_CPUSET"

    @classmethod
    def take(cls) -> dict[str, Any]:
        return {
            "kernel": platform.release(),
            "kernel_upstream": cls._read(Path("/proc/version_signature")),
            "cpu": cls._cpuinfo("model name"),
            "microcode": cls._cpuinfo("microcode"),
            "bios": cls._read(Path("/sys/class/dmi/id/bios_version")),
            "governor": cls._governor(),
            "turbo_off": cls._read(cls.CPU / "intel_pstate/no_turbo"),
            "smt": cls._read(cls.CPU / "smt/control"),
            "client_cpus": sorted(cls.client_cpus()),
            "online_cpus": cls._read(cls.CPU / "online"),
            "db_cpus": os.environ.get(cls.DB_CPUS_VARIABLE, "unknown"),
            "db_cpuset": os.environ.get(cls.DB_CPUSET_VARIABLE, "unknown"),
        }

    @staticmethod
    def client_cpus() -> set[int]:
        affinity = getattr(os, "sched_getaffinity", None)  # Linux only; the same check on any OS
        if affinity is not None:
            return set(affinity(0))
        return set(range(os.cpu_count() or 1))

    @staticmethod
    def cpu_list(value: str) -> set[int]:
        cpus: set[int] = set()
        for part in filter(None, value.split(",")):
            if not part.replace("-", "").isdigit():
                return set()
            first, _, last = part.partition("-")
            cpus.update(range(int(first), int(last or first) + 1))
        return cpus

    @staticmethod
    def _read(path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8").strip()
        except OSError:
            return "unknown"

    @classmethod
    def _cpuinfo(cls, field: str) -> str:
        for line in cls._read(Path("/proc/cpuinfo")).splitlines():
            if line.startswith(field):
                return line.split(":", 1)[1].strip()
        return "unknown"

    @classmethod
    def _governor(cls) -> str:
        cpu = min(cls.client_cpus())
        return cls._read(cls.CPU / f"cpu{cpu}/cpufreq/scaling_governor")
