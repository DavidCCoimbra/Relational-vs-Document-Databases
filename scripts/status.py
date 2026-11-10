# ruff: noqa: T201 - a command-line report: it prints
"""Progress of a level, running or finished, from its session folder; read-only.

It reads `data/manifests/<session>/`: `plan.txt` (every step of the level, written when the level
starts), `progress.log` (when each step started and ended) and the `.done` marks. The time left
comes from how long each step took in the last finished session of the same level, or from the
mean of the steps done so far. Safe to run in a second terminal while a level measures.

Run: python3 -I scripts/status.py [--session NAME]   (or: make status)
     python3 -I scripts/status.py --line --session NAME   (the short line each step prints)
"""

from __future__ import annotations

import argparse
import re
import statistics
from dataclasses import dataclass, field
from datetime import UTC, datetime, time, timedelta
from pathlib import Path

MANIFESTS = Path("data/manifests")
SESSION_NAME = re.compile(
    r"^(?P<started>\d{4}_\d{2}_\d{2}_\d{6})_(?P<prefix>.+)_(?P<version>[0-9a-f]+)$"
)
# Each line starts with its UTC date and time; older logs have only the time.
LOG_LINE = re.compile(
    r"^(?:(?P<day>\d{4}-\d{2}-\d{2}) )?(?P<clock>\d{2}:\d{2}:\d{2})"
    r"\s+(?P<event>\w+)\s+(?P<name>\S+)"
)
BAR_WIDTH = 40
FINISHED_MARK = "finished"
PLAN_FILE = "plan.txt"
LOG_FILE = "progress.log"
DONE_SUFFIX = ".done"


@dataclass
class SessionLog:
    """What `progress.log` says: when each step started and ended, and which one failed."""

    started: dict[str, datetime] = field(default_factory=dict)
    ended: dict[str, datetime] = field(default_factory=dict)
    failed: set[str] = field(default_factory=set)
    order: list[str] = field(default_factory=list)

    @classmethod
    def read(cls, path: Path, day: datetime) -> SessionLog:
        log = cls()
        if not path.exists():
            return log
        offset, previous = timedelta(0), None
        for line in path.read_text(encoding="utf-8").splitlines():
            match = LOG_LINE.match(line)
            if match is None:
                continue
            hours, minutes, seconds = (int(part) for part in match["clock"].split(":"))
            clock = time(hours, minutes, seconds)
            if match["day"]:
                logged = datetime.strptime(match["day"], "%Y-%m-%d").replace(tzinfo=UTC)
                moment = datetime.combine(logged.date(), clock, tzinfo=UTC)
            else:
                moment = datetime.combine(day.date(), clock, tzinfo=UTC) + offset
                if previous is not None and moment < previous:
                    offset += timedelta(days=1)
                    moment += timedelta(days=1)
            previous = moment
            event, name = match["event"], match["name"].removesuffix(":")
            match event:
                case "start":
                    log.started[name] = moment
                    log.failed.discard(name)
                    if name not in log.order:
                        log.order.append(name)
                case "done":
                    log.ended[name] = moment
                case "failed":
                    log.failed.add(name)
        return log

    def durations(self) -> dict[str, float]:
        return {
            name: (self.ended[name] - start).total_seconds()
            for name, start in self.started.items()
            if name in self.ended and self.ended[name] >= start
        }


@dataclass
class Session:
    path: Path

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def prefix(self) -> str:
        match = SESSION_NAME.match(self.name)
        return match["prefix"] if match else self.name

    @property
    def started_at(self) -> datetime:
        match = SESSION_NAME.match(self.name)
        if match is None:
            return datetime.fromtimestamp(self.path.stat().st_mtime, UTC)
        return datetime.strptime(match["started"], "%Y_%m_%d_%H%M%S").replace(tzinfo=UTC)

    @property
    def finished(self) -> bool:
        return (self.path / FINISHED_MARK).exists()

    @property
    def log(self) -> SessionLog:
        return SessionLog.read(self.path / LOG_FILE, self.started_at)

    def plan(self) -> list[str]:
        plan = self.path / PLAN_FILE
        if plan.exists():
            return [line for line in plan.read_text(encoding="utf-8").split() if line]
        return self.log.order

    def done(self) -> set[str]:
        return {path.name.removesuffix(DONE_SUFFIX) for path in self.path.glob(f"*{DONE_SUFFIX}")}


@dataclass
class Progress:
    session: Session
    reference: Session | None
    now: datetime

    def __post_init__(self) -> None:
        self.plan = self.session.plan()
        self.log = self.session.log
        self.done = [step for step in self.plan if step in self.session.done()]
        self.left = [step for step in self.plan if step not in self.done]
        self.failed = [step for step in self.left if step in self.log.failed]

    @property
    def fraction(self) -> float:
        return len(self.done) / len(self.plan) if self.plan else 0.0

    @property
    def complete(self) -> bool:
        return self.session.finished or not self.left

    @property
    def current(self) -> str | None:
        if self.complete or self.failed:
            return None
        running = [step for step in self.left if step in self.log.started]
        return running[-1] if running else None

    def expected(self) -> dict[str, float]:
        """Seconds each step should take: the reference session, else the mean so far."""
        known = self.reference.log.durations() if self.reference else {}
        so_far = self.log.durations()
        fallback = statistics.mean(so_far.values()) if so_far else None
        steps = {step: known.get(step, fallback) for step in self.plan}
        return {step: seconds for step, seconds in steps.items() if seconds is not None}

    def seconds_left(self) -> float | None:
        if self.complete:
            return 0.0
        expected = self.expected()
        if not expected:
            return None
        total = 0.0
        for step in self.left:
            seconds = expected.get(step, statistics.mean(expected.values()))
            if step == self.current:
                ran = (self.now - self.log.started[step]).total_seconds()
                seconds = max(seconds - ran, 0.0)
            total += seconds
        return total

    def bar(self) -> str:
        filled = round(self.fraction * BAR_WIDTH)
        return "[" + "#" * filled + "." * (BAR_WIDTH - filled) + "]"

    def eta(self) -> str:
        left = self.seconds_left()
        if left is None:
            return "unknown until a step finishes"
        if self.complete:
            return "finished"
        source = f"from {self.reference.name}" if self.reference else "from the steps so far"
        at = (self.now + timedelta(seconds=left)).strftime("%H:%M UTC")
        return f"~{duration(left)}, around {at} ({source})"

    def report(self) -> str:
        rows = [
            ("session", self.session.name),
            (
                "progress",
                f"{self.bar()} {100 * self.fraction:.1f}%  {len(self.done)} done, "
                f"{len(self.failed)} failed, {len(self.left)} left of {len(self.plan)}",
            ),
        ]
        if self.current:
            ran = duration((self.now - self.log.started[self.current]).total_seconds())
            rows.append(("now", f"{self.current} (started {ran} ago)"))
        if self.failed:
            rows.append(("failed", f"{', '.join(self.failed)}: see its .log in the session folder"))
        rows.append(("elapsed", duration(self.elapsed())))
        rows.append(("eta", self.eta()))
        last = self.last_done()
        if last:
            rows.append(("last", last))
        return "\n".join(f"{label:<10}{value}" for label, value in rows)

    def line(self) -> str:
        left = self.seconds_left()
        eta = f" · eta ~{duration(left)}" if left else ""
        return f"[{len(self.done) + 1}/{len(self.plan)}] {100 * self.fraction:.0f}%{eta}"

    def elapsed(self) -> float:
        times = [*self.log.started.values(), *self.log.ended.values()]
        if not times:
            return 0.0
        end = max(times) if self.complete else self.now
        return (end - min(times)).total_seconds()

    def last_done(self) -> str | None:
        durations = self.log.durations()
        ended = [step for step in self.done if step in self.log.ended]
        if not ended:
            return None
        step = max(ended, key=lambda name: self.log.ended[name])
        return f"{step} done in {duration(durations.get(step, 0.0))}"


def duration(seconds: float) -> str:
    whole = round(seconds)
    hours, rest = divmod(whole, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}h {minutes:02d}m"
    if minutes:
        return f"{minutes}m {secs:02d}s"
    return f"{secs}s"


def sessions(manifests: Path) -> list[Session]:
    folders = [path for path in manifests.iterdir() if path.is_dir()] if manifests.is_dir() else []
    tracked = (LOG_FILE, PLAN_FILE)
    return [Session(path) for path in sorted(folders) if any((path / f).exists() for f in tracked)]


def reference_for(session: Session, every: list[Session]) -> Session | None:
    finished = [
        other
        for other in every
        if other.prefix == session.prefix and other.finished and other.name != session.name
    ]
    return finished[-1] if finished else None


def main() -> None:
    parser = argparse.ArgumentParser(description="Progress of a level, from its session folder.")
    parser.add_argument("--session", help="the session folder's name; by default the newest")
    parser.add_argument("--manifests", type=Path, default=MANIFESTS)
    parser.add_argument("--line", action="store_true", help="one short line, for each step")
    args = parser.parse_args()
    every = sessions(args.manifests)
    if args.session:
        chosen = next((s for s in every if s.name == args.session), None)
        if chosen is None:
            raise SystemExit(f"no session {args.session} in {args.manifests}")
    elif every:
        chosen = every[-1]
    else:
        raise SystemExit(f"no session in {args.manifests}")
    progress = Progress(chosen, reference_for(chosen, every), datetime.now(UTC))
    print(progress.line() if args.line else progress.report())


if __name__ == "__main__":
    main()
