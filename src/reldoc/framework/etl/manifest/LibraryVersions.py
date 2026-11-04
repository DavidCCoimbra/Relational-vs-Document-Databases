from __future__ import annotations

from importlib.metadata import version
from typing import ClassVar


class LibraryVersions:
    RECORDED: ClassVar[tuple[str, ...]] = (
        "mysql-connector-python",
        "pandas",
        "pyarrow",
        "pymongo",
        "sqlalchemy",
    )

    @classmethod
    def current(cls) -> dict[str, str]:
        return {name: version(name) for name in cls.RECORDED}
