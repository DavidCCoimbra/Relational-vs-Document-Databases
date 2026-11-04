from __future__ import annotations

import logging
import re
import time
from typing import TYPE_CHECKING

import pytest

from reldoc.framework.core.logs.enums.LogLevel import LogLevel
from reldoc.framework.core.logs.LoggingSetup import LoggingSetup

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

_LINE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z (\w+)\s+(\S+) \| (.*)$")


@pytest.fixture(autouse=True)
def restore_root_logger() -> Iterator[None]:
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    yield
    for handler in root.handlers:
        handler.close()
    root.handlers[:] = handlers
    root.setLevel(level)


def test_writes_to_the_log_file_even_without_a_logs_directory(tmp_path: Path) -> None:
    LoggingSetup.configure(LogLevel.INFO)
    logging.getLogger("reldoc.test").info("hello")

    log_file = tmp_path / "logs" / "run.log"
    assert "hello" in log_file.read_text(encoding="utf-8")


def test_writes_to_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    LoggingSetup.configure(LogLevel.INFO)
    logging.getLogger("reldoc.test").info("hello")

    assert "hello" in capsys.readouterr().err


def test_one_line_per_event_with_time_level_and_logger(
    capsys: pytest.CaptureFixture[str],
) -> None:
    LoggingSetup.configure(LogLevel.INFO)
    logging.getLogger("reldoc.test").warning("disk almost full")

    match = _LINE.match(capsys.readouterr().err.strip())
    assert match is not None
    assert match.groups() == ("WARNING", "reldoc.test", "disk almost full")


def test_times_are_in_utc() -> None:
    LoggingSetup.configure(LogLevel.INFO)

    for handler in logging.getLogger().handlers:
        assert handler.formatter is not None
        assert handler.formatter.converter is time.gmtime


def test_messages_below_the_level_are_dropped(capsys: pytest.CaptureFixture[str]) -> None:
    LoggingSetup.configure(LogLevel.WARNING)
    logging.getLogger("reldoc.test").info("noise")

    assert "noise" not in capsys.readouterr().err


def test_calling_it_twice_does_not_duplicate_lines(capsys: pytest.CaptureFixture[str]) -> None:
    LoggingSetup.configure(LogLevel.INFO)
    LoggingSetup.configure(LogLevel.INFO)
    logging.getLogger("reldoc.test").info("once")

    assert capsys.readouterr().err.count("once") == 1


def test_log_levels_read_from_text() -> None:
    assert LogLevel("WARNING") is LogLevel.WARNING
    assert [level.value for level in LogLevel] == ["DEBUG", "INFO", "WARNING", "ERROR"]
