from __future__ import annotations

import importlib.util
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from types import ModuleType

SCRIPT = Path(__file__).parents[3] / "scripts" / "status.py"


def load_status() -> ModuleType:
    spec = importlib.util.spec_from_file_location("status", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["status"] = module
    spec.loader.exec_module(module)
    return module


status = load_status()

PLAN = ["01-rebuild", "02-time", "03-optimize", "98-summary"]


def session(root: Path, name: str, log: list[str], *, done: list[str], finished: bool) -> Path:
    folder = root / name
    folder.mkdir()
    (folder / "plan.txt").write_text("\n".join(PLAN) + "\n", encoding="utf-8")
    (folder / "progress.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    for step in done:
        (folder / f"{step}.done").touch()
    if finished:
        (folder / "finished").touch()
    return folder


def finished_level(root: Path) -> None:
    session(
        root,
        "2026_11_09_100000_level-1_aaaaaaaaaaaa",
        [
            "10:00:00  start  01-rebuild",
            "10:02:00  done   01-rebuild",
            "10:02:00  start  02-time",
            "10:12:00  done   02-time",
            "10:12:00  start  03-optimize",
            "10:13:00  done   03-optimize",
            "10:13:00  start  98-summary",
            "10:13:10  done   98-summary",
        ],
        done=PLAN,
        finished=True,
    )


def running_level(root: Path) -> None:
    session(
        root,
        "2026_11_10_230000_level-1_bbbbbbbbbbbb",
        [
            "23:58:00  start  01-rebuild  [1/4] 0%",
            "00:00:00  done   01-rebuild",
            "00:00:00  start  02-time  [2/4] 25% · eta ~11m 10s",
        ],
        done=["01-rebuild"],
        finished=False,
    )


def progress(root: Path, now: datetime) -> Any:
    every = status.sessions(root)
    current = every[-1]
    return status.Progress(current, status.reference_for(current, every), now)


def test_a_running_level_counts_its_steps_and_knows_the_current_one(tmp_path: Path) -> None:
    finished_level(tmp_path)
    running_level(tmp_path)

    shown = progress(tmp_path, datetime(2026, 11, 11, 0, 4, tzinfo=UTC))

    assert shown.done == ["01-rebuild"]
    assert shown.current == "02-time"
    assert shown.fraction == 0.25
    assert shown.line().startswith("[2/4] 25%")


def test_the_time_left_comes_from_the_last_finished_session_of_the_same_level(
    tmp_path: Path,
) -> None:
    finished_level(tmp_path)
    running_level(tmp_path)

    shown = progress(tmp_path, datetime(2026, 11, 11, 0, 4, tzinfo=UTC))

    assert shown.reference is not None
    assert shown.reference.name.endswith("aaaaaaaaaaaa")
    assert shown.seconds_left() == (600 - 240) + 60 + 10


def test_a_log_that_crosses_midnight_keeps_its_order(tmp_path: Path) -> None:
    running_level(tmp_path)

    log = status.sessions(tmp_path)[0].log

    assert log.durations() == {"01-rebuild": 120.0}


def test_a_dated_log_resumed_days_later_keeps_its_days(tmp_path: Path) -> None:
    session(
        tmp_path,
        "2026_11_10_100000_level-1_cccccccccccc",
        [
            "2026-11-10 10:00:00  start  01-rebuild  [1/4] 0%",
            "2026-11-10 10:02:00  done   01-rebuild",
            "2026-11-13 09:00:00  start  02-time  [2/4] 25%",
        ],
        done=["01-rebuild"],
        finished=False,
    )

    shown = progress(tmp_path, datetime(2026, 11, 13, 9, 1, tzinfo=UTC))

    assert shown.log.durations() == {"01-rebuild": 120.0}
    assert shown.current == "02-time"
    assert shown.elapsed() == 3 * 86400 - 3600 + 60


def test_without_a_reference_the_steps_so_far_set_the_pace(tmp_path: Path) -> None:
    running_level(tmp_path)

    shown = progress(tmp_path, datetime(2026, 11, 11, 0, 1, tzinfo=UTC))

    assert shown.reference is None
    assert shown.seconds_left() == (120 - 60) + 120 + 120


def test_a_finished_level_reports_finished(tmp_path: Path) -> None:
    finished_level(tmp_path)

    report = progress(tmp_path, datetime(2026, 11, 12, tzinfo=UTC)).report()

    assert "100.0%  4 done, 0 failed, 0 left of 4" in report
    assert "eta       finished" in report
