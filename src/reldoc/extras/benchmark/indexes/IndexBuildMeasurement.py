from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.extras.benchmark.indexes.dtos.IndexBuildOutcomeDto import IndexBuildOutcomeDto
from reldoc.extras.tuning.indexes.IndexBuildTimer import IndexBuildTimer

if TYPE_CHECKING:
    from collections.abc import Sequence

    from reldoc.bootstrap.Workbench import Workbench


class IndexBuildMeasurement(IMeasurement[IndexBuildOutcomeDto]):
    def __init__(self, workbench: Workbench, groups: Sequence[int], *, repeats: int) -> None:
        self._workbench = workbench
        self._groups = groups
        self._repeats = repeats

    @override
    def run(self) -> IndexBuildOutcomeDto:
        workbench = self._workbench
        report = MeasurementReport(
            workbench, "index-builds", groups=list(self._groups), repeats=self._repeats
        )
        with report:
            seconds = {
                str(kit.target): IndexBuildTimer.median_times(
                    kit.index_manager(), self._groups, repeats=self._repeats
                )
                for kit in workbench.kits
            }
            report.body["build_seconds_by_group"] = seconds
        return IndexBuildOutcomeDto(seconds, report.path)
