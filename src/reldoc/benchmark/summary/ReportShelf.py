from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

type Report = dict[str, Any]


class ReportShelf:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def latest(
        self, pattern: str, accept: Callable[[Report], bool] = lambda _: True
    ) -> Report | None:
        for path in sorted(
            self._directory.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True
        ):
            report: Report = json.loads(path.read_text(encoding="utf-8"))
            if report.get("status", "succeeded") == "succeeded" and accept(report):
                return report
        return None

    def latest_etl(self) -> Report | None:
        return self.latest(
            "*-*.json", lambda report: "run_id" in report and bool(report.get("loads"))
        )

    @staticmethod
    def optimized(report: Report) -> bool:
        return bool(report.get("parameters", {}).get("improvements"))
