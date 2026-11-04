from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime
    from pathlib import Path

    from reldoc.ingestion.verify.dtos.VerifyCheckDto import VerifyCheckDto


@dataclass(frozen=True, slots=True)
class VerifyReport:
    checked_at: datetime
    seed: int
    checks: list[VerifyCheckDto]

    @property
    def passed(self) -> bool:
        return all(check.passed for check in self.checks)

    def write(self, directory: Path) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"verify-{self.checked_at:%Y%m%dT%H%M%SZ}.json"
        body = {**asdict(self), "passed": self.passed}

        path.write_text(
            json.dumps(body, indent=2, default=str, ensure_ascii=False) + "\n", encoding="utf-8"
        )

        return path
