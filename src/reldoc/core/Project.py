from __future__ import annotations

from importlib.metadata import version
from typing import ClassVar


class Project:
    """The project's public identity. The only place its name is written in code.

    `NAME` must match `name` and the script in `[project.scripts]` of pyproject.toml; the
    version is read from the installed package, so it only lives in pyproject.toml.
    """

    NAME: ClassVar[str] = "reldoc"
    VERSION: ClassVar[str] = version(NAME)
