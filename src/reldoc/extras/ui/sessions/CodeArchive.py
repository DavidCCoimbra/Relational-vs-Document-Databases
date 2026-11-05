from __future__ import annotations

import difflib
import hashlib
import tarfile
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


class CodeArchive:
    """The code each session ran, from the archives `scripts/code_version.sh` keeps in data/code."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def files(self, version: str) -> dict[str, bytes]:
        found = sorted(self._directory.glob(f"*_{version}.tar.gz"))
        if not found:
            return {}
        with tarfile.open(found[-1], "r:gz") as archive:
            return {
                member.name.removeprefix("./"): archive.extractfile(member).read()  # type: ignore[union-attr]
                for member in archive.getmembers()
                if member.isfile()
            }

    def changes(self, old: str, new: str) -> dict[str, list[str]]:
        before, after = self.files(old), self.files(new)
        digest = {name: hashlib.sha256(content).hexdigest() for name, content in before.items()}
        return {
            "changed": sorted(
                n
                for n in after
                if n in before and hashlib.sha256(after[n]).hexdigest() != digest[n]
            ),
            "added": sorted(n for n in after if n not in before),
            "removed": sorted(n for n in before if n not in after),
        }

    def diff(self, old: str, new: str, name: str) -> str:
        def lines(version: str) -> list[str]:
            content = self.files(version).get(name, b"")
            return content.decode("utf-8", errors="replace").splitlines(keepends=True)

        return "".join(
            difflib.unified_diff(lines(old), lines(new), f"{old}/{name}", f"{new}/{name}")
        )
