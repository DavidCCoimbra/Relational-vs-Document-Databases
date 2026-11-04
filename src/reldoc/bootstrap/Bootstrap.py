from __future__ import annotations

from typing import TYPE_CHECKING

from reldoc.bootstrap.Workbench import Workbench

if TYPE_CHECKING:
    from reldoc.framework.core.config.enums.Target import Target
    from reldoc.framework.core.config.Settings import Settings
    from reldoc.workload.contracts.IProbedStore import IProbedStore
    from reldoc.workload.improvements.dtos.StoreImprovementsDto import StoreImprovementsDto


class Bootstrap:
    @staticmethod
    def create_store(
        target: Target, settings: Settings, improvements: StoreImprovementsDto | None = None
    ) -> IProbedStore:
        return Workbench(settings).kit(target).store(improvements)
