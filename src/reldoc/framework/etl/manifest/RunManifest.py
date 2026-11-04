from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING, Any

from reldoc.framework.etl.manifest.InputFileDto import InputFileDto
from reldoc.framework.etl.manifest.LibraryVersions import LibraryVersions
from reldoc.framework.etl.manifest.LoadRecordDto import LoadRecordDto
from reldoc.framework.etl.manifest.RunStatus import RunStatus
from reldoc.framework.etl.parquet.StoredTableDto import StoredTableDto
from reldoc.framework.etl.quality.GateReport import GateReport

if TYPE_CHECKING:
    from collections.abc import Mapping
    from datetime import datetime
    from pathlib import Path

    from reldoc.framework.core.config.DataLevel import DataLevel
    from reldoc.framework.core.config.Target import Target
    from reldoc.framework.etl.pipeline.PipelineStage import PipelineStage


@dataclass(slots=True)
class RunManifest:
    run_id: str
    started_at: datetime
    seed: int
    level: DataLevel
    code_version: str
    workers: int
    batch_sizes: Mapping[Target, int]
    stages: list[PipelineStage]
    libraries: dict[str, str] = field(default_factory=LibraryVersions.current)
    status: RunStatus = RunStatus.RUNNING
    error: str | None = None
    sources: list[str] = field(default_factory=list[str])
    inputs: list[InputFileDto] = field(default_factory=list[InputFileDto])
    transformers: list[str] = field(default_factory=list[str])
    gates: list[GateReport] = field(default_factory=list[GateReport])
    artifacts: list[StoredTableDto] = field(default_factory=list[StoredTableDto])
    loads: list[LoadRecordDto] = field(default_factory=list[LoadRecordDto])
    reused_parquet: bool = False
    concurrent_loads: bool = False
    finished_at: datetime | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def write(self, directory: Path) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{self.run_id}.json"
        path.write_text(
            json.dumps(self.to_dict(), indent=2, default=str, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return path
