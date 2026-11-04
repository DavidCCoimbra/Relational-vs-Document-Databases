from __future__ import annotations

from typing import TYPE_CHECKING, Any

from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter

if TYPE_CHECKING:
    from reldoc.bootstrap.Workbench import Workbench
    from reldoc.framework.core.config.enums.Target import Target


class EngineStateReader:
    @staticmethod
    def state(workbench: Workbench) -> dict[Target, dict[str, Any]]:
        return {
            kit.target: {
                **kit.server_state(),
                "cpu_usec": DatabaseCpuMeter.container_usec(kit.hostname()),
            }
            for kit in workbench.kits
        }
