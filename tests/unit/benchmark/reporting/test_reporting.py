from __future__ import annotations

import json
from typing import TYPE_CHECKING

from reldoc.benchmark.metrics.NullRunObserver import NullRunObserver
from reldoc.benchmark.reporting.DatabaseCpuMeter import DatabaseCpuMeter
from reldoc.benchmark.reporting.EnvironmentSnapshot import EnvironmentSnapshot
from reldoc.benchmark.reporting.ManifestFile import ManifestFile
from reldoc.framework.core.Project import Project

if TYPE_CHECKING:
    from pathlib import Path

    import pytest


def test_a_manifest_is_saved_under_its_name_with_a_timestamp(tmp_path: Path) -> None:
    manifest = ManifestFile(tmp_path / "manifests", "preflight")
    manifest.save({"checks": []})
    assert manifest.path.name.startswith("preflight-")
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


def test_the_null_observer_accepts_everything() -> None:
    observer = NullRunObserver()
    observer.run_started("mysql", "uniform", 4)
    observer.operation("mysql", "R1", 0.1, failed=False)
    observer.transactions_retried("mysql", 2)
    observer.run_finished("mysql", "uniform")
