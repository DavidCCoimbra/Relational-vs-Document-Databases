from __future__ import annotations

from typing import TYPE_CHECKING, override

from reldoc.benchmark.measurement.contracts.IMeasurement import IMeasurement
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.benchmark.storage.dtos.StorageOutcomeDto import StorageOutcomeDto

if TYPE_CHECKING:
    from reldoc.bootstrap.Workbench import Workbench


class StorageMeasurement(IMeasurement[StorageOutcomeDto]):
    def __init__(self, workbench: Workbench, *, label: str) -> None:
        self._workbench = workbench
        self._label = label

    @override
    def run(self) -> StorageOutcomeDto:
        kits = self._workbench.kits
        with MeasurementReport(
            self._workbench, f"storage-{self._label}", label=self._label
        ) as report:
            for kit in kits:
                kit.index_manager().refresh_statistics()
            sizes = {
                kit.target: {
                    "data_bytes": kit.index_manager().data_bytes(),
                    "index_bytes": kit.index_manager().size_bytes(),
                }
                for kit in kits
            }
            report.body["sizes"] = sizes
        return StorageOutcomeDto(sizes, report.path)
