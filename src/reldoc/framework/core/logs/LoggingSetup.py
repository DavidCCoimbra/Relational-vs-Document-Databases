from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from reldoc.framework.core.logs.enums.LogLevel import LogLevel


class LoggingSetup:
    FORMAT: ClassVar[str] = "%(asctime)s %(levelname)-7s %(name)s | %(message)s"
    DATE_FORMAT: ClassVar[str] = "%Y-%m-%dT%H:%M:%SZ"
    LOG_FILE: ClassVar[Path] = Path("logs") / "run.log"

    @classmethod
    def configure(cls, level: LogLevel) -> None:
        formatter = logging.Formatter(cls.FORMAT, datefmt=cls.DATE_FORMAT)
        formatter.converter = time.gmtime
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        cls.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(cls.LOG_FILE, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logging.basicConfig(level=level, handlers=[handler, file_handler], force=True)
