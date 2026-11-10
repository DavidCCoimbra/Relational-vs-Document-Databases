from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from reldoc.benchmark.reporting.MeasurementReport import MeasurementReport

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

type Report = dict[str, Any]


class ReportShelf:
    def __init__(self, directory: Path, session: str | None = None) -> None:
        self._directory = directory
        self.session = session if session is not None else self._newest_session()

    @property
    def session_folder(self) -> Path | None:
        """Where the level kept its progress log, when the session came from a level."""
        return self._directory / self.session if self.session else None

    def latest(
        self, pattern: str, accept: Callable[[Report], bool] = lambda _: True
    ) -> Report | None:
        for path in sorted(self._directory.glob(pattern), key=lambda p: p.name, reverse=True):
            report: Report = json.loads(path.read_text(encoding="utf-8"))
            if (
                report.get("status", MeasurementReport.SUCCEEDED) == MeasurementReport.SUCCEEDED
                and (not self.session or report.get("session") == self.session)
                and accept(report)
            ):
                return report
        return None

    def all(self, pattern: str, accept: Callable[[Report], bool] = lambda _: True) -> list[Report]:
        """Every succeeded report of the session that matches, oldest first."""
        found = []
        for path in sorted(self._directory.glob(pattern), key=lambda p: p.name):
            report: Report = json.loads(path.read_text(encoding="utf-8"))
            if (
                report.get("status", MeasurementReport.SUCCEEDED) == MeasurementReport.SUCCEEDED
                and (not self.session or report.get("session") == self.session)
                and accept(report)
            ):
                found.append(report)
        return found

    def _newest_session(self) -> str:
        for path in sorted(self._directory.glob("*.json"), key=lambda p: p.name, reverse=True):
            session = json.loads(path.read_text(encoding="utf-8")).get("session")
            if session:
                return str(session)
        return ""

    def latest_etl(self) -> Report | None:
        return self.latest("*_etl_*.json", lambda report: bool(report.get("loads")))

    @staticmethod
    def optimized(report: Report) -> bool:
        return bool(report.get("parameters", {}).get("improvements"))
