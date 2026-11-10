from __future__ import annotations

import re
from datetime import UTC, datetime, time, timedelta
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from pathlib import Path


class SessionTimes:
    LOG: ClassVar[str] = "progress.log"
    LINE: ClassVar[re.Pattern[str]] = re.compile(
        r"^(?:(?P<day>\d{4}-\d{2}-\d{2}) )?(?P<clock>\d{2}:\d{2}:\d{2})"
        r"\s+(?P<event>start|done)\s+(?P<step>\S+)"
    )
    STARTED: ClassVar[re.Pattern[str]] = re.compile(r"^(?P<started>\d{4}_\d{2}_\d{2})_\d{6}_")
    DAY: ClassVar[str] = "%Y_%m_%d"
    LOGGED_DAY: ClassVar[str] = "%Y-%m-%d"

    def __init__(self, started: dict[str, datetime], ended: dict[str, datetime]) -> None:
        self._started = started
        self._ended = ended

    @classmethod
    def read(cls, folder: Path) -> SessionTimes | None:
        log = folder / cls.LOG
        match = cls.STARTED.match(folder.name)
        if not log.exists() or match is None:
            return None
        day = datetime.strptime(match["started"], cls.DAY).replace(tzinfo=UTC)
        started: dict[str, datetime] = {}
        ended: dict[str, datetime] = {}
        previous: datetime | None = None
        for line in log.read_text(encoding="utf-8").splitlines():
            found = cls.LINE.match(line)
            if found is None:
                continue
            if found["day"]:
                logged = datetime.strptime(found["day"], cls.LOGGED_DAY).replace(tzinfo=UTC)
                moment = cls._moment(logged, found["clock"])
            else:
                moment = cls._moment(day, found["clock"])
                if previous is not None and moment < previous:
                    day += timedelta(days=1)
                    moment += timedelta(days=1)
            previous = moment
            match found["event"]:
                case "start":
                    started[found["step"]] = moment
                case "done":
                    ended[found["step"]] = moment
        return cls(started, ended)

    def steps(self) -> list[tuple[str, float]]:
        """Each finished step and its seconds, in the order they ran."""
        return [
            (step, (self._ended[step] - start).total_seconds())
            for step, start in sorted(self._started.items(), key=lambda item: item[1])
            if step in self._ended
        ]

    def total_seconds(self) -> float:
        """From the first step's start to the last line logged so far."""
        moments = [*self._started.values(), *self._ended.values()]
        return (max(moments) - min(moments)).total_seconds() if moments else 0.0

    @staticmethod
    def duration(seconds: float) -> str:
        hours, rest = divmod(round(seconds), 3600)
        minutes, secs = divmod(rest, 60)
        if hours:
            return f"{hours}h {minutes:02d}m"
        if minutes:
            return f"{minutes}m {secs:02d}s"
        return f"{secs}s"

    @staticmethod
    def _moment(day: datetime, clock: str) -> datetime:
        hours, minutes, seconds = (int(part) for part in clock.split(":"))
        return datetime.combine(day.date(), time(hours, minutes, seconds), tzinfo=UTC)
