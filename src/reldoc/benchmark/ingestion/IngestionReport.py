from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING, Any

from reldoc.benchmark.ingestion.IngestionSampleDto import IngestionSampleDto
from reldoc.benchmark.ingestion.IngestionSummarizer import IngestionSummarizer

if TYPE_CHECKING:
    from collections.abc import Mapping
    from datetime import datetime
    from pathlib import Path


@dataclass(slots=True)
class IngestionReport:
    started_at: datetime
    level: str
    sample_seed: int
    workload_seed: int
    code_version: str
    batch_sizes: Mapping[str, int]
    pause_s: float
    samples: list[IngestionSampleDto] = field(default_factory=list[IngestionSampleDto])
    environment: dict[str, Any] = field(default_factory=dict[str, Any])
    status: str = "running"
    error: str | None = None

    def write(self, directory: Path) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"ingestion-{self.level}-{self.started_at:%Y%m%dT%H%M%SZ}.json"
        body: dict[str, Any] = {
            **asdict(self),
            "summary": [asdict(item) for item in IngestionSummarizer.summarize(self.samples)],
        }
        path.write_text(
            json.dumps(body, indent=2, default=str, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        return path
