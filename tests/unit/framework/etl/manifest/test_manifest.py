from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from reldoc.framework.core.config.enums.DataLevel import DataLevel
from reldoc.framework.core.files.JsonFile import JsonFile
from reldoc.framework.etl.manifest.dtos.RunManifestDto import RunManifestDto
from reldoc.framework.etl.manifest.enums.RunStatus import RunStatus
from reldoc.framework.etl.manifest.LibraryVersions import LibraryVersions
from reldoc.framework.etl.pipeline.enums.PipelineStage import PipelineStage

if TYPE_CHECKING:
    from pathlib import Path


def manifest() -> RunManifestDto:
    return RunManifestDto(
        run_id="20261104T120000Z-abcd1234",
        started_at=datetime(2026, 11, 4, 12, tzinfo=UTC),
        seed=42,
        level=DataLevel.BASE,
        code_version="test",
        workers=1,
        session="2026_11_04_120000_level-1_abc",
        batch_sizes={},
        stages=list(PipelineStage.all()),
    )


def test_a_new_manifest_is_running() -> None:
    assert manifest().status is RunStatus.RUNNING


def test_the_library_versions_are_recorded() -> None:
    libraries = manifest().libraries

    assert sorted(libraries) == sorted(LibraryVersions.RECORDED)
    assert all(libraries.values())


def test_the_manifest_saves_as_json(tmp_path: Path) -> None:
    built = manifest()
    path = JsonFile.save(tmp_path / "manifests" / f"{built.run_id}.json", built.to_dict())

    assert path.name == "20261104T120000Z-abcd1234.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["status"] == "running"
    assert saved["level"] == "100k"
    assert saved["stages"] == ["transform", "load"]
    assert saved["started_at"].startswith("2026-11-04 12:00:00")
