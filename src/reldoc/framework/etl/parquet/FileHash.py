from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from pathlib import Path


class FileHash:
    CHUNK_BYTES: ClassVar[int] = 1 << 20

    @classmethod
    def sha256(cls, path: Path) -> str:
        """Read in chunks, so a big file never sits whole in memory."""
        digest = hashlib.sha256()
        with path.open("rb") as fh:
            while chunk := fh.read(cls.CHUNK_BYTES):
                digest.update(chunk)
        return digest.hexdigest()
