from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING
from unittest.mock import MagicMock

from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.benchmark.reporting.EngineStateReader import EngineStateReader
from reldoc.benchmark.reporting.EnvironmentSnapshot import EnvironmentSnapshot
from reldoc.benchmark.reporting.ManifestFile import ManifestFile
from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport
from reldoc.framework.core.Project import Project

if TYPE_CHECKING:
    from pathlib import Path

    import pytest


def test_a_manifest_is_saved_under_its_name_with_a_timestamp(tmp_path: Path) -> None:
    manifest = ManifestFile(tmp_path / "manifests", "preflight")
    manifest.save({"checks": []})
    assert re.fullmatch(r"\d{4}_\d{2}_\d{2}_\d{6}_preflight\.json", manifest.path.name)
    assert json.loads(manifest.path.read_text(encoding="utf-8")) == {"checks": []}


def test_the_database_cpu_comes_from_the_container_cgroup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scope = tmp_path / "docker-abc123def.scope"
    scope.mkdir()
    (scope / "cpu.stat").write_text("usage_usec 4200\nuser_usec 4000\n", encoding="utf-8")
    monkeypatch.setattr(DatabaseCpuMeter, "CGROUPS", tmp_path)
    assert DatabaseCpuMeter.container_usec("abc123") == 4200
    assert DatabaseCpuMeter.container_usec("other") is None
    assert DatabaseCpuMeter.unknown() is None


def test_cpu_lists_expand_ranges() -> None:
    assert EnvironmentSnapshot.cpu_list("0-2,5") == {0, 1, 2, 5}


def test_the_cpu_variables_carry_the_project_prefix() -> None:
    assert f"{Project.NAME.upper()}_DB_CPUS" == EnvironmentSnapshot.DB_CPUS_VARIABLE


def test_a_report_saves_its_progress_then_its_outcome(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(EnvironmentSnapshot, "take", lambda: {})
    monkeypatch.setattr(EngineStateReader, "state", lambda _: {})
    workbench = MagicMock()
    workbench.settings.app.manifests_dir = tmp_path
    workbench.settings.app.monitoring = True
    report = MeasurementReport(workbench, "thresholds", rounds=4)

    report.body["samples"] = [1]
    report.save_progress()
    running = json.loads(report.path.read_text(encoding="utf-8"))
    with report:
        report.body["samples"] = [1, 2]
    finished = json.loads(report.path.read_text(encoding="utf-8"))

    assert (running["status"], running["samples"]) == ("running", [1])
    assert (finished["status"], finished["samples"]) == ("succeeded", [1, 2])
    assert finished["parameters"] == {"rounds": 4}
    assert finished["monitoring"] is True
