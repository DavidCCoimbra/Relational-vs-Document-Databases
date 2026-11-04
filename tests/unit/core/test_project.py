from __future__ import annotations

import tomllib
from pathlib import Path

from reldoc.framework.core.Project import Project

_PYPROJECT = Path(__file__).parents[3] / "pyproject.toml"


def test_the_name_matches_the_package_and_the_executable() -> None:
    project = tomllib.loads(_PYPROJECT.read_text(encoding="utf-8"))["project"]

    assert project["name"] == Project.NAME
    assert Project.NAME in project["scripts"]


def test_the_version_comes_from_pyproject() -> None:
    project = tomllib.loads(_PYPROJECT.read_text(encoding="utf-8"))["project"]

    assert project["version"] == Project.VERSION
