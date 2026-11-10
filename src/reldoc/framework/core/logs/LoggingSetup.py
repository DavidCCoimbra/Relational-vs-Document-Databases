from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from reldoc.framework.core.logs.enums.LogLevel import LogLevel


class LoggingSetup:
    FORMAT: ClassVar[str] = "%(asctime)s %(levelname)-7s %(name)s | %(message)s"
    DATE_FORMAT: ClassVar[str] = "%Y-%m-%dT%H:%M:%SZ"

    @classmethod
    def configure(cls, level: LogLevel) -> None:
        formatter = logging.Formatter(cls.FORMAT, datefmt=cls.DATE_FORMAT)
        formatter.converter = time.gmtime
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        logging.basicConfig(level=level, handlers=[handler], force=True)
