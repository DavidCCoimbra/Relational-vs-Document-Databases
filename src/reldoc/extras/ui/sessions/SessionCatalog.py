from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import TYPE_CHECKING, ClassVar

from reldoc.extras.ui.sessions.dtos.SessionDto import SessionDto
from reldoc.extras.ui.sessions.dtos.StepDto import StepDto

if TYPE_CHECKING:
    from pathlib import Path


class SessionCatalog:
    NAME: ClassVar[re.Pattern[str]] = re.compile(
        r"^(?P<time>\d{4}_\d{2}_\d{2}_\d{6})_level-(?P<level>\d)(?P<monitoring>-monitoring)?"
        r"(?:-s\d+)?_(?P<version>\w+)$"
    )
    LOG_LINE: ClassVar[re.Pattern[str]] = re.compile(
        r"^(?P<h>\d\d):(?P<m>\d\d):(?P<s>\d\d)\s+(?P<event>start|done|skip|failed)\s+(?P<step>\S+?):?(\s|$)"
    )

    def __init__(self, manifests_dir: Path) -> None:
        self._dir = manifests_dir

    def sessions(self) -> list[SessionDto]:
        found = []
        for folder in self._dir.iterdir() if self._dir.is_dir() else []:
            match = self.NAME.match(folder.name)
            if folder.is_dir() and match:
                found.append(
                    SessionDto(
                        name=folder.name,
                        started=datetime.strptime(match["time"], "%Y_%m_%d_%H%M%S").replace(
                            tzinfo=UTC
                        ),
                        level=match["level"],
                        monitoring=bool(match["monitoring"]),
                        code_version=match["version"],
                        finished=(folder / "finished").exists(),
                        folder=folder,
                    )
                )
        return sorted(found, key=lambda session: session.name, reverse=True)

    def steps(self, session: SessionDto) -> list[StepDto]:
        began: dict[str, int] = {}
        steps: dict[str, StepDto] = {}
        log = session.folder / "progress.log"
        lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        for line in lines:
            match = self.LOG_LINE.match(line)
            if not match:
                continue
            at = int(match["h"]) * 3600 + int(match["m"]) * 60 + int(match["s"])
            name, event = match["step"], match["event"]
            if event == "start":
                began[name] = at
                steps[name] = StepDto(name, "running", None)
            elif event == "done":
                seconds = (at - began[name]) % 86400 if name in began else None
                steps[name] = StepDto(name, "done", seconds)
            elif event == "skip":
                steps[name] = StepDto(name, "skipped, done earlier", None)
            else:
                steps[name] = StepDto(name, "FAILED", None)
        return list(steps.values())

    @staticmethod
    def log(session: SessionDto, step: str) -> str:
        path = session.folder / f"{step}.log"
        return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
