from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path


class ManifestFile:
    def __init__(self, directory: Path, name: str) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / f"{name}-{datetime.now(UTC):%Y%m%dT%H%M%SZ}.json"

    def save(self, body: dict[str, Any]) -> None:
        self.path.write_text(json.dumps(body, indent=2, default=str) + "\n", encoding="utf-8")
