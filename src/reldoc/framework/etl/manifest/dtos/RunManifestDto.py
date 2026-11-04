from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING, Any

from reldoc.framework.etl.manifest.dtos.InputFileDto import InputFileDto
from reldoc.framework.etl.manifest.dtos.LoadRecordDto import LoadRecordDto
from reldoc.framework.etl.manifest.enums.RunStatus import RunStatus
from reldoc.framework.etl.manifest.LibraryVersions import LibraryVersions
from reldoc.framework.etl.parquet.dtos.StoredTableDto import StoredTableDto
from reldoc.framework.etl.quality.dtos.GateReportDto import GateReportDto

if TYPE_CHECKING:
    from collections.abc import Mapping
    from datetime import datetime

    from reldoc.framework.core.config.enums.DataLevel import DataLevel
    from reldoc.framework.core.config.enums.Target import Target
    from reldoc.framework.etl.pipeline.enums.PipelineStage import PipelineStage


@dataclass(slots=True)
class RunManifestDto:
    run_id: str
    started_at: datetime
    seed: int
    level: DataLevel
    code_version: str
    workers: int
    session: str
    batch_sizes: Mapping[Target, int]
    stages: list[PipelineStage]
    libraries: dict[str, str] = field(default_factory=LibraryVersions.current)
    status: RunStatus = RunStatus.RUNNING
    error: str | None = None
    sources: list[str] = field(default_factory=list[str])
    inputs: list[InputFileDto] = field(default_factory=list[InputFileDto])
    transformers: list[str] = field(default_factory=list[str])
    gates: list[GateReportDto] = field(default_factory=list[GateReportDto])
    artifacts: list[StoredTableDto] = field(default_factory=list[StoredTableDto])
    loads: list[LoadRecordDto] = field(default_factory=list[LoadRecordDto])
    finished_at: datetime | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
