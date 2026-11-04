from __future__ import annotations

from importlib.metadata import version
from typing import ClassVar


class Project:
    NAME: ClassVar[str] = "reldoc"
    VERSION: ClassVar[str] = version(NAME)
