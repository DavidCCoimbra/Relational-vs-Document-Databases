from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path


class JsonFile:
    @staticmethod
    def save(path: Path, body: dict[str, Any]) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(body, indent=2, default=str, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        return path
